import unittest
from serial_camera import SerialCamera, PresencaCamera

class FakePort:
    timeout = 0
    def __init__(self): self.rx=bytearray(); self.commands=[]; self.drop=False
    @property
    def in_waiting(self): return len(self.rx)
    def read(self,n): a=self.rx[:n]; del self.rx[:n]; return bytes(a)
    def reset_input_buffer(self): self.rx.clear()
    def write(self,data):
        a,b,c=data.decode().strip().split(';'); self.commands.append(a)
        reply={'PING':f'PONG;{b}','INICIO':f'PRONTO;{b}','RESULTADO':f'ACK;{b};{c}\nPULSO_CONCLUIDO;{b}','REARME':f'REARMADO;{b}'}[a]
        if not self.drop: self.rx.extend(('TENSAO;2.20;APROVADO\n'+reply+'\n').encode())
        return len(data)

class Testes(unittest.TestCase):
    def test_presence(self):
        g=PresencaCamera()
        for i in range(20): self.assertFalse(g.atualizar(True,i*.2))
        for i in range(10): self.assertFalse(g.atualizar(False,5+i*.15))
        for i in range(4): self.assertFalse(g.atualizar(True,7+i*.1))
        self.assertTrue(g.atualizar(True,7.4));g.bloquear()
        for i in range(30): self.assertFalse(g.atualizar(True,8+i*.1))
        for i in range(10): g.atualizar(False,12+i*.15)
        for i in range(4): self.assertFalse(g.atualizar(True,14+i*.1))
        self.assertTrue(g.atualizar(True,14.4))
    def test_tempos_roi_v4(self):
        g = PresencaCamera(5, 5, vazio_s=0.2, presente_s=1.5)
        for t in (0, .1, .2, .3, .4):
            self.assertFalse(g.atualizar(False, t))
        self.assertTrue(g.armado)
        for t in (1, 1.1, 1.2, 1.3, 2.49):
            self.assertFalse(g.atualizar(True, t))
        self.assertTrue(g.atualizar(True, 2.5))
        g.bloquear()
        self.assertFalse(g.atualizar(True, 4))
        self.assertFalse(g.armado)

    def test_resultados(self):
        p=FakePort(); s=SerialCamera(p,.05);s.conectar()
        for i,r in enumerate(('OK','NOK','INCONCLUSIVO')):
            id=str(i)*32;s.iniciar(id);self.assertEqual(s.finalizar(id,r,True),'confirmado');s.rearmar()
        self.assertEqual(p.commands.count('RESULTADO'),3)
    def test_cancelado(self):
        p=FakePort();s=SerialCamera(p,.05);s.conectar();s.iniciar('a'*32)
        self.assertEqual(s.finalizar('a'*32,'INCONCLUSIVO',False),'erro');self.assertNotIn('RESULTADO',p.commands)
    def test_timeout_sem_reenvio(self):
        p=FakePort();s=SerialCamera(p,.02);s.conectar();s.iniciar('a'*32);p.drop=True
        self.assertEqual(s.finalizar('a'*32,'OK',True),'erro');self.assertEqual(s.finalizar('a'*32,'OK',True),'erro');self.assertEqual(p.commands.count('RESULTADO'),1)
    def test_duplicado(self):
        p=FakePort();s=SerialCamera(p,.05);s.conectar();s.iniciar('a'*32);s.finalizar('a'*32,'OK',True)
        self.assertEqual(s.finalizar('a'*32,'OK',True),'erro');self.assertEqual(p.commands.count('RESULTADO'),1)
if __name__=='__main__': unittest.main()
