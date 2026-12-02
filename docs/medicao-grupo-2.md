# Medição de tensão do Grupo 2

## O que mudou

- Os dois firmwares que medem tensão em A0 agora usam divisor 30 kΩ/7,5 kΩ, referência nominal de 5 V, média de 20 amostras com intervalo de 2 ms e limite de aprovação de 2,70 V. A medição roda sem interromper o processamento do ciclo. [Documentação do Arduino Uno R3](https://docs.arduino.cc/retired/boards/arduino-uno-rev3-with-long-pins/)
- O D8 continua sendo a saída de liberação da Estação 3. Os LEDs opcionais do código avulso foram omitidos dos firmwares compartilhados.
- Os firmwares integrados enviam `TENSAO;valor;resultado;GRUPO2` a 9600 baud. O leitor também entende a linha do código avulso `Tensao: 2.70 V -> APROVADO` e as mensagens anteriores de três campos.
- A aba Tensão mostra o limite de 2,70 V e identifica o perfil de cada leitura. O resultado informado pelo firmware anterior permanece associado ao limite anterior de 1,10 V. O leitor acrescenta o campo de perfil ao SQLite na primeira execução com `--gravar`, preservando os registros existentes.

## Qual arquivo usar

- `Estacoes_2_3_Integradas/Estacoes_2_3_Integradas.ino` é a variante compartilhada que usa o sensor no D2.
- `Estacao3_Camera_Pulso/Estacao3_Camera_Pulso.ino` é a variante de bancada em que a câmera inicia o ciclo.

## Teste em bancada

Confirme o divisor físico de 30 kΩ e 7,5 kΩ, o GND comum e a referência real do Uno com multímetro. O valor de 25 V exibido no painel é só o fundo de escala teórico da conversão. Consulte `Estacoes_2_3_Integradas/LEIA-ME.txt` para a montagem de bancada. Antes de gravar a variante correspondente à placa, deixe o mestre e os motores desconectados.

Para acompanhar as leituras na aba Tensão, execute o leitor com a porta COM da placa e a opção de gravação. Por exemplo, `python Estacoes_2_3_Integradas/ler_tensao.py COM3 --gravar`. Use uma aplicação por vez nessa porta.

Os dois sketches foram compilados para o Arduino Uno R3. Os testes usaram mensagens e bancos descartáveis para verificar formato novo, compatibilidade com o legado e preservação das leituras. A calibração com multímetro e a gravação na placa estão pendentes.
