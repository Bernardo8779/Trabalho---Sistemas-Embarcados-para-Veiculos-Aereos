[README (2) (1).md](https://github.com/user-attachments/files/35579628/README.2.1.md)

# Trabalho — Sistemas Embarcados para Veículos Aéreos

## Aprimoramento do controlador YMFC-AL

O trabalho integra quatro recursos de diagnóstico em bancada ao firmware original para Arduino Uno (ATmega328P) e MPU-6050. Os algoritmos de PID, estimativa de atitude e compensação original dos motores foram preservados. A versão experimental não está validada para voo.

## Integrantes

| Nome | Nº USP |
|---|---|
| Bernardo Barreiros Fialho | 14561281 |
| Daniel Vittor Gonçalves Costa | 14565577 |
| Eduardo Branbila Souza Rodrigues Gavazzi | 14567012 |
| Marcus Vinicius Ferreira França | 14594382 |
| Natália Santos de Souza Fernandes | 14681386 |

## Modificações

| Área | Implementação |
|---|---|
| Bateria | Aquisição A0, coeficientes ajustáveis em centivolts, filtro IIR, estados com histerese e indicador de queda transitória |
| Tempo real | Medição de tempo antes da espera de 4 ms, período observado, estatísticas em janelas de 1000 ciclos e desvios de deadline |
| Vibrações | Aquisição dos três eixos a 250 Hz nominal, RMS da componente alternada e pico a pico em blocos de 125 amostras; FFT externa |
| Telemetria | Pacotes binários de 30 bytes, sequência, XOR, fila circular de quatro pacotes e gravação CSV em Python |

### 1. Monitoramento energético
A leitura original do ADC é reutilizada pelo módulo `BatteryDiag` no controlador. O diagnóstico mantém uma estimativa independente, filtrada e classificada. Os coeficientes iniciais reproduzem a conversão original; não representam uma calibração experimental. A tensão de diagnóstico não altera os comandos dos motores nem substitui a compensação original. Os estados são 0 normal, 1 atenção, 2 crítico e 3 leitura fora da faixa. Limites ilustrativos para bateria 3S: atenção a 10,8 V, crítico a 10,0 V, com histerese; não são limites certificados. O bit 4 do campo `battery_flags` indica queda momentânea superior a 0,40 V em relação ao valor filtrado anterior. O sketch de setup permite medir a média de 64 amostras antes da configuração original. Utilize apenas o divisor de tensão original, nunca conecte a bateria diretamente a A0.

### 2. Monitoramento temporal
O controlador registra o tempo transcorrido desde a marca temporal do ciclo anterior até o ponto imediatamente anterior à espera de 4000 µs, bem como o período observado. São enviados mínimo, máximo, média, quantidade de excedências de 4000 µs e máximo desvio absoluto do período nominal. O tempo medido inclui esperas de pulsos e instrumentação do ciclo anterior, portanto não é utilização exclusiva da CPU nem WCET. Os campos em µs são limitados a 32767 no pacote. A janela reinicia a cada 1000 ciclos, aproximadamente 4 s.

### 3. Vibrações
O modo experimental do sketch de calibração lê o acelerômetro em ±2 g, com DLPF configurado e intervalo nominal de 4 ms. O cálculo incremental de Welford permite obter RMS alternado sem armazenar todo o bloco. Os indicadores de pico a pico são inteiros sem sinal; as unidades são contagens do sensor (16384 LSB/g nominal). O leitor externo grava timestamps para análise espectral. A FFT rejeita lacunas maiores que 1,5 vezes o intervalo mediano e interpola o pequeno jitter. O modo de diagnóstico não executa testes dos motores. Use uma fonte externa de vibração, sem hélices.

### 4. Telemetria
No controlador, são enviados pacotes tipo 1 a 10 Hz nominal, após o trecho de pulsos. No diagnóstico de vibração, os pacotes tipo 2 contêm amostras brutas e os tipo 3 contêm estatísticas e bateria. A fila é limitada a 120 bytes de armazenamento de pacotes, além dos metadados; descarta novas mensagens quando cheia. `availableForWrite()` evita esperar por espaço serial. A transmissão UART ainda gera interrupções e pode afetar o tempo de execução. O checksum XOR é simples, não é CRC robusto. O buffer é volátil; não registra dados após desligamento.

## Arquivos modificados

### Firmware Arduino

| Arquivo | Funcionalidade |
|---|---|
| `YMFC-AL_Flight_controller.ino` | Controlador de voo original, acrescido do monitoramento da bateria, das estatísticas temporais do laço de controle e da transmissão de telemetria. |
| `YMFC-AL_esc_calibrate.ino` | Preserva as rotinas originais de calibração dos ESCs e acrescenta um modo experimental de aquisição e análise de vibrações nos três eixos do acelerômetro, com transmissão de dados e diagnóstico da bateria. |
| `YMFC-AL_setup.ino` | Mantém a configuração original do receptor e do sensor inercial, acrescentando a leitura média de 64 amostras do ADC para auxiliar na calibração da tensão da bateria. |
| `Diagnostics.h` | Cabeçalho auxiliar que reúne os algoritmos de monitoramento da bateria (`BatteryDiag`), análise temporal (`TimingDiag`), estatísticas de vibração (`AxisDiag`) e telemetria (`TelemetryDiag`), além dos coeficientes de calibração. |

Cada sketch está em uma pasta independente para o Arduino IDE, com uma cópia idêntica de `Diagnostics.h`. Dessa forma, cada projeto pode ser compilado separadamente, sem conflitos entre as funções `setup()` e `loop()`. Os três arquivos `.ino` foram modificados para integrar as novas funcionalidades; o cabeçalho concentra as rotinas auxiliares compartilhadas. Caso os coeficientes de calibração sejam alterados, as três cópias devem ser atualizadas.

As rotinas originais foram mantidas no código. Os modos experimentais são habilitados por padrão em `Flight_controller` e `esc_calibrate`.

### Ferramentas auxiliares em Python

| Arquivo | Funcionalidade |
|---|---|
| `tools/calibrate_battery.py` | Calcula os coeficientes de calibração da tensão a partir de dois pares de medições do ADC e do multímetro. |
| `tools/telemetry_reader.py` | Recebe e decodifica os pacotes binários da comunicação serial, verifica o checksum e grava os dados em arquivos CSV. |
| `tools/vibration_analysis.py` | Processa as amostras do acelerômetro registradas em CSV e gera a análise espectral por FFT. |
| `README.md` | Documenta as melhorias, a organização dos arquivos, os procedimentos de bancada e as limitações da implementação. |

## Procedimento de bancada

**Não conectar ESCs nem motores, remover hélices e manter a alimentação de propulsão desconectada.** No controlador experimental D4–D7 são entradas; o código original ainda altera os registradores PORTD (pull-ups), portanto isso não substitui a desconexão física. A versão não é destinada a voo.

1. Abra `YMFC-AL_setup/YMFC-AL_setup.ino`, selecione Arduino Uno e carregue. Abra o monitor serial a 57600 baud. Envie `B` para a leitura A0 ou `S` para continuar o procedimento original de configuração. Para calibração, registre dois valores médios ADC e respectivas tensões medidas com multímetro no circuito original. Execute `python tools/calibrate_battery.py ADC1 V1 ADC2 V2` e copie os coeficientes retornados para os três `Diagnostics.h`.
2. Carregue o sketch de vibração; ele não depende da calibração do receptor. Feche o monitor serial e execute `python tools/telemetry_reader.py COM3 --seconds 30 --out logs_vib` (substitua COM3 pela porta correta). O sensor precisa responder em 0x68 ou 0x69. Sem sensor detectado não há amostras.
3. Execute `python tools/vibration_analysis.py logs_vib/type_2.csv` para gerar o espectro.
4. Carregue o controlador experimental. Ele ainda exige configuração EEPROM válida e receptor ativo com throttle baixo, conforme a rotina original. Registre `python tools/telemetry_reader.py COM3 --seconds 60 --out logs_fc`. Os dados são gravados em `type_1.csv`.

Dependências Python: `pip install pyserial numpy matplotlib`.

## Protocolo

Cabeçalho A5 5A, tipo (1 byte), sequência uint16 little-endian, 12 campos de 16 bits little-endian e XOR dos bytes do tipo até o último campo. Os nomes de campos e conversão dos contadores sem sinal constam em `tools/telemetry_reader.py`. A sequência conta tentativas de enfileiramento; lacunas podem indicar descarte ou perda na comunicação. Ângulos em décimos de grau; tensão em centivolts. O timestamp das vibrações usa `micros()` de 32 bits, com tratamento de rollover na FFT.

## Compilação e validação

Selecionar Arduino Uno no Arduino IDE, ou executar `arduino-cli compile --fqbn arduino:avr:uno YMFC-AL_setup` (repetir para cada pasta). O core AVR precisa estar instalado. Não foi possível compilar para AVR neste ambiente: Arduino CLI e toolchain AVR não estão instalados. Não foram realizados testes com hardware, nem medições de Flash/SRAM e jitter. Nenhum resultado experimental é alegado.

| Ensaio proposto | Métrica |
|---|---|
| Calibração com multímetro | Erro absoluto de tensão em V |
| Variação de tensão em bancada | Tempo de resposta e transições de estado |
| Execução do controlador | Tempo mínimo, médio, máximo e deadlines |
| Vibração controlada | RMS, pico a pico e frequências dominantes |
| Comunicação serial | Lacunas de sequência e descartes da fila |
| Compilação AVR | Flash e SRAM utilizadas |

A versão atual implementa telemetria binária (não um segundo protocolo CSV embarcado), com CSV produzido no computador. Não foi implementada persistência de logs, escalonamento multirrate do controle nem alterações de ganho do PID. A sinalização original por LED permanece inalterada; os novos estados da bateria aparecem na telemetria.
