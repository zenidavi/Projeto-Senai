# Recuperação da Estação 3 — modelo V4

O backup de 26/11 recuperado em 04/12/2026 contém o peso V4 original, o dataset de treinamento e calibrações locais. Esta atualização preserva a interface Midnight da main e o protocolo de comunicação já publicado, sem substituir a aplicação por cópias anteriores encontradas dentro do arquivo.

## Modelo e dados

- YOLOv8n, classes na ordem: `tampa_nok`, `tampa_ok`, `vazio`.
- Caminho esperado: `runs/estacao3/tampa_v4/weights/best.pt`.
- SHA-256 do peso original: `58a5bf71dc8315690ea2066bbebc2dd464440e179152c18edbc4ac108178a92d`.
- Tamanho: 6.513.578 bytes.
- Dataset: 233 imagens (167 treino, 44 validação, 22 teste); exportação YOLOv8.
- Referência informada nos metadados da exportação: [Roboflow V4](https://universe.roboflow.com/davi-ramos/estacao3-tampa-piloto/dataset/4), licença declarada CC BY 4.0.
- Configuração recuperada: até 150 épocas, imagem 640, batch 16, patience 30. O CSV registra 89 épocas. Na época 59, maior mAP50–95 registrada: 85,606%, mAP50 99,5%, precision 99,497%, recall 100%. Métricas de validação, não garantia de desempenho real.

Os pesos, imagens e ROI calibrada não estão neste commit. Guarde o backup privado e copie o peso para o caminho esperado. Verifique com `Get-FileHash .\runs\estacao3\tampa_v4\weights\best.pt -Algorithm SHA256`. Para treinar, extraia a exportação em `dataset_roboflow_v4`; ajuste o caminho absoluto de `path` em data.yaml à instalação atual. Para operar, calibre a ROI em modo manual sem Serial, conforme a interface /roi.

## Execução (Windows)

Na raiz do projeto:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Em dois terminais:

```powershell
$env:ESTACAO3_CAMERA="1"
$env:ESTACAO3_PULSO_BANCADA="1"
.\.venv\Scripts\python.exe supervisorio\app.py
```

```powershell
$env:ESTACAO3_CAMERA="1"
$env:ESTACAO3_COM="COM19"
$env:ESTACAO3_PULSO_BANCADA="1"
.\.venv\Scripts\python.exe inferencia.py
```

COM19 e câmera 1 são exemplos da instalação do SENAI. Confirme a porta e a câmera antes de operar. O modo automático requer ROI configurada. Comece com a ROI vazia.

## Rearme recuperado

Os logs e comandos aplicados em 26/11 mostram 5 frames e 0,2 s para ausência; 5 frames e 1,5 s para presença. O código de backup V4 anterior a esse ajuste ainda usava os padrões originais; os parâmetros acima foram reaplicados à versão publicada. A ausência de detecção na ROI conta como vazio no modo de bancada; detecções ambíguas na borda continuam bloqueando confirmação. O Uno confirma o pulso local, não a recepção pelo mestre. O pulso é de 300 ms, D8 → D9, com GND comum. Não é um sistema de segurança: a ausência visual pode ter falsos negativos e o sinal pode ocorrer fora da janela de recepção do mestre. Valide com a potência dos motores desligada e com o instrutor.

A versão resultante não foi validada fisicamente. A calibração depende da posição da webcam e da iluminação.
