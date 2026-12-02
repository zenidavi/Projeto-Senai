"""Protocolo de bancada: camera inicia, Uno confirma e pulsa D8.
Nao autoriza movimento real sem intertravamento/confirmacao de mesa parada.
"""
import re
import time
from uuid import uuid4


def classificar_presenca(deteccoes, usa_vazio, classes_peca, limiar=0.70):
    """True: uma peca; False: vazio confirmado; None: cena incerta.
    Modelos antigos preservam o criterio de ausencia de deteccao.
    """
    if not usa_vazio:
        return bool(deteccoes)
    if len(deteccoes) != 1:
        return None
    d = deteccoes[0]
    if d['confianca'] < limiar:
        return None
    if d['classe'] == 'vazio':
        return False
    if d['classe'] in classes_peca:
        return True
    return None


class PresencaCamera:
    """Requer vazio inicial, presenca consistente e vazio apos o ciclo."""
    def __init__(self, frames=5, rearm_frames=10, vazio_s=1.0, presente_s=0.3):
        self.frames = frames
        self.rearm_frames = rearm_frames
        self.vazio_s = vazio_s
        self.presente_s = presente_s
        self.armado = False
        self.contagem = 0
        self.desde = None
        self.vazio = 0
        self.vazio_desde = None

    def atualizar(self, presente, agora):
        # None = cena ambigua/desconhecida. Nao equivale a vazio.
        if presente is None:
            self.contagem, self.desde = 0, None
            self.vazio, self.vazio_desde = 0, None
            return False
        if presente:
            self.vazio, self.vazio_desde = 0, None
            if self.contagem == 0:
                self.desde = agora
            self.contagem += 1
        else:
            self.contagem, self.desde = 0, None
            if self.vazio == 0:
                self.vazio_desde = agora
            self.vazio += 1
        if self.vazio >= self.rearm_frames and agora - self.vazio_desde >= self.vazio_s:
            self.armado = True
        return (self.armado and self.contagem >= self.frames and
                agora - self.desde >= self.presente_s)

    def bloquear(self):
        self.armado = False
        self.contagem, self.desde = 0, None
        self.vazio, self.vazio_desde = 0, None


class SerialCamera:
    def __init__(self, porta, timeout=2.0):
        if porta is None:
            raise RuntimeError('COM indisponivel; teste de pulso bloqueado.')
        self.porta = porta
        self.timeout = timeout
        self.id = None
        self.concluido = False
        self.falha = False
        self.buffer = bytearray()
        self.porta.timeout = 0.05

    def _linhas(self):
        n = min(self.porta.in_waiting, 512)
        if n:
            self.buffer.extend(self.porta.read(n))
        if len(self.buffer) > 2048:
            raise RuntimeError('Buffer Serial excedido.')
        while b'\n' in self.buffer:
            raw, _, rest = self.buffer.partition(b'\n')
            self.buffer = bytearray(rest)
            yield raw.decode('ascii', errors='replace').strip()

    def _erro(self, msg):
        self.falha = True
        raise RuntimeError(msg)

    def _enviar(self, texto):
        if self.falha:
            raise RuntimeError('Serial bloqueada; reinicie com a bancada vazia.')
        msg = (texto + '\n').encode('ascii')
        if self.porta.write(msg) != len(msg):
            self._erro('Escrita Serial incompleta; nao repetir comando.')

    def _esperar(self, esperados):
        # Aceita ACK e PULSO_CONCLUIDO na mesma leitura, na ordem correta.
        pendentes = list(esperados)
        prazo = time.monotonic() + self.timeout
        while time.monotonic() < prazo:
            for linha in self._linhas():
                if linha.startswith('TENSAO;') or not linha:
                    continue  # Estacao 2 nao integrada nesta fase.
                if pendentes and linha == pendentes[0]:
                    pendentes.pop(0)
                elif linha.startswith(('ERRO;', 'ESTACOES_2_3;', 'CAMERA;')):
                    self._erro('Arduino: ' + linha)
                else:
                    self._erro('Resposta inesperada: ' + linha)
            if not pendentes:
                return
            time.sleep(0.005)
        self._erro('Sem confirmacao: ' + pendentes[0] + '. Nao reenviar.')

    def conectar(self):
        # Somente na inicializacao, descarta banner/medicoes antigas antes do PING.
        self.porta.reset_input_buffer()
        token = uuid4().hex
        self._enviar(f'PING;{token};CAMERA')
        self._esperar([f'PONG;{token}'])

    def drenar(self):
        for linha in self._linhas():
            if linha and not linha.startswith('TENSAO;'):
                self._erro('Serial inesperada: ' + linha)

    def iniciar(self, ciclo_id):
        if self.id is not None or not re.fullmatch(r'[0-9a-f]{32}', ciclo_id):
            self._erro('Ciclo ativo ou ID invalido.')
        self.id = ciclo_id
        self._enviar(f'INICIO;{ciclo_id};CAMERA')
        self._esperar([f'PRONTO;{ciclo_id}'])

    def finalizar(self, ciclo_id, resultado, liberar):
        if not liberar or self.falha or self.id != ciclo_id or self.concluido:
            self.falha = True
            return 'erro'
        if resultado not in ('OK', 'NOK', 'INCONCLUSIVO'):
            self.falha = True
            return 'erro'
        try:
            self._enviar(f'RESULTADO;{ciclo_id};{resultado}')
            self._esperar([f'ACK;{ciclo_id};{resultado}', f'PULSO_CONCLUIDO;{ciclo_id}'])
            self.concluido = True
            return 'confirmado'
        except (RuntimeError, OSError, ValueError) as exc:
            self.falha = True
            print('FALHA SERIAL (nao repetir pulso):', exc)
            return 'erro'

    def rearmar(self):
        if not self.concluido or self.id is None:
            self._erro('Rearme sem ciclo concluido.')
        self._enviar(f'REARME;{self.id};CAMERA')
        self._esperar([f'REARMADO;{self.id}'])
        self.id, self.concluido = None, False
