// BANCADA SEM MESTRE: camera inicia ciclo. D8 desconectado de motor/mestre.
// A0 e medicao de tensao preservados; nao ha TCRT5000 nem entrada D2.
#include <Arduino.h>
#include <string.h>
const byte PINO_TENSAO = A0;
const byte PINO_LIBERAR = 8;
// ===== ESTACAO 2 =====
const float R1_OHMS = 30000.0f;
const float R2_OHMS = 7500.0f;
const float VREF_ADC = 5.0f;  // Conferir a referencia real do Uno com multimetro
const float TENSAO_MINIMA_V = 2.70f;
const byte NUM_AMOSTRAS = 20;
const unsigned long ENTRE_AMOSTRAS_MS = 2UL;
const unsigned long ENTRE_MEDICOES_MS = 540UL;
unsigned long ultimaMedicaoInicio = 0;
unsigned long ultimaAmostra = 0;
unsigned long somaADC = 0;
byte amostras = 0;
bool amostrando = false;

const unsigned long TIMEOUT_INSPECAO_MS = 20000UL;
const unsigned long DURACAO_PULSO_MS = 300UL;
enum Estado { LIVRE, INSPECIONANDO, PULSANDO, BLOQUEADO, FALHA };
Estado estado = LIVRE;
unsigned long estadoDesde = 0;
char idCiclo[33] = "";
char linha[100];
byte posicao = 0;
bool linhaLonga = false;
bool sessaoPronta = false;
bool idValido(const char *s) {
  if (strlen(s) != 32) return false;
  for (byte i = 0; i < 32; ++i) {
    char c = s[i];
    if (!((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'))) return false;
  }
  return true;
}

void atualizarCiclo(unsigned long agora) {
  if (estado == PULSANDO && agora - estadoDesde >= DURACAO_PULSO_MS) {
    digitalWrite(PINO_LIBERAR, LOW);
    digitalWrite(LED_BUILTIN, LOW);
    estado = BLOQUEADO;
    Serial.print(F("PULSO_CONCLUIDO;")); Serial.println(idCiclo);
  } else if (estado == INSPECIONANDO && agora - estadoDesde >= TIMEOUT_INSPECAO_MS) {
    digitalWrite(PINO_LIBERAR, LOW);
    estado = FALHA;
    Serial.println(F("ERRO;TIMEOUT_INSPECAO"));
  }
}
void processarLinha(char *texto, unsigned long agora) {
  atualizarCiclo(agora); // prazo prevalece sobre mensagens tardias
  char *a = strchr(texto, ';');
  if (!a) return;
  *a++ = 0;
  char *b = strchr(a, ';');
  if (!b) return;
  *b++ = 0;
  if (strchr(b, ';') || !idValido(a)) return;
  if (strcmp(texto, "PING") == 0 && estado == LIVRE && !sessaoPronta && strcmp(b, "CAMERA") == 0) {
    sessaoPronta = true;
    Serial.print(F("PONG;")); Serial.println(a); return;
  }
  if (!sessaoPronta) return;
  if (strcmp(texto, "INICIO") == 0 && estado == LIVRE && strcmp(b, "CAMERA") == 0 && strcmp(a, idCiclo) != 0) {
    strcpy(idCiclo, a); estado = INSPECIONANDO; estadoDesde = agora;
    Serial.print(F("PRONTO;")); Serial.println(idCiclo); return;
  }
  if (strcmp(texto, "RESULTADO") == 0 && estado == INSPECIONANDO && strcmp(a, idCiclo) == 0 &&
      (strcmp(b, "OK") == 0 || strcmp(b, "NOK") == 0 || strcmp(b, "INCONCLUSIVO") == 0)) {
    estado = PULSANDO;
    digitalWrite(PINO_LIBERAR, HIGH); digitalWrite(LED_BUILTIN, HIGH);
    estadoDesde = millis();
    Serial.print(F("ACK;")); Serial.print(idCiclo); Serial.print(';'); Serial.println(b); return;
  }
  if (strcmp(texto, "REARME") == 0 && estado == BLOQUEADO && strcmp(a, idCiclo) == 0 && strcmp(b, "CAMERA") == 0) {
    estado = LIVRE;
    Serial.print(F("REARMADO;")); Serial.println(idCiclo); return;
  }
  Serial.println(F("ERRO;COMANDO_FORA_DE_ESTADO"));
}
void atualizarSerial(unsigned long agora) {
  for (byte n = 0; n < 32 && Serial.available() > 0; ++n) {
    char c = char(Serial.read());
    if (c == '\r') continue;
    if (c == '\n') {
      linha[posicao] = '\0';
      if (!linhaLonga && posicao > 0) processarLinha(linha, agora);
      else if (linhaLonga) Serial.println(F("ERRO;LINHA_MUITO_LONGA"));
      posicao = 0;
      linhaLonga = false;
    } else if (posicao < sizeof(linha) - 1 && !linhaLonga) {
      linha[posicao++] = c;
    } else {
      linhaLonga = true;
    }
  }
}

void atualizarTensao(unsigned long agora) {
  if (!amostrando) {
    if (agora - ultimaMedicaoInicio < ENTRE_MEDICOES_MS) return;
    ultimaMedicaoInicio = agora;
    analogRead(PINO_TENSAO); // descarta a primeira conversao
    somaADC = 0;
    amostras = 0;
    ultimaAmostra = agora;
    amostrando = true;
    return;
  }
  if (agora - ultimaAmostra < ENTRE_AMOSTRAS_MS) return;
  ultimaAmostra = agora;
  somaADC += analogRead(PINO_TENSAO);
  ++amostras;
  if (amostras == NUM_AMOSTRAS) {
    float mediaADC = float(somaADC) / NUM_AMOSTRAS;
    float tensaoPilha = (mediaADC * VREF_ADC / 1023.0f)
                        * (R1_OHMS + R2_OHMS) / R2_OHMS;
    Serial.print(F("TENSAO;"));
    Serial.print(tensaoPilha, 2);
    Serial.print(';');
    Serial.print(tensaoPilha >= TENSAO_MINIMA_V ? F("APROVADO") : F("REPROVADO"));
    Serial.println(F(";GRUPO2"));
    amostrando = false;
  }
}

void setup() {
  digitalWrite(PINO_LIBERAR, LOW); pinMode(PINO_LIBERAR, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT); digitalWrite(LED_BUILTIN, LOW);
  analogReference(DEFAULT); delay(15); analogRead(PINO_TENSAO);
  Serial.begin(9600); ultimaMedicaoInicio = millis() - ENTRE_MEDICOES_MS;
  Serial.println(F("CAMERA;BANCADA_V1"));
}
void loop() {
  atualizarCiclo(millis());
  atualizarSerial(millis());
  atualizarCiclo(millis());
  atualizarTensao(millis());
}
