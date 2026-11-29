[README_Uno.md](https://github.com/user-attachments/files/35580770/README_Uno.md)
# Trabalho — Sistemas Embarcados para Veículos Aéreos

## Aprimoramento do controlador YMFC-AL

Partimos do firmware YMFC-AL, desenvolvido para Arduino Uno (ATmega328P) e MPU-6050, com a proposta de melhorar a forma como acompanhamos o funcionamento do controlador em bancada. Escolhemos quatro frentes de trabalho: monitoramento da bateria, desempenho temporal, análise de vibrações e telemetria. Mantivemos os algoritmos originais de PID, estimativa de atitude e compensação dos motores, pois o foco do grupo está no diagnóstico do sistema. A versão desenvolvida é experimental e ainda não foi validada para voo.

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
Para aproveitar a aquisição já existente no controlador, utilizamos a leitura original do ADC no módulo `BatteryDiag`. A partir dela, obtemos uma estimativa independente da tensão, com filtragem e classificação do estado da bateria. Os coeficientes iniciais reproduzem a conversão original; não representam uma calibração experimental. A tensão de diagnóstico não altera os comandos dos motores nem substitui a compensação original. Os estados são 0 normal, 1 atenção, 2 crítico e 3 leitura fora da faixa. Limites ilustrativos para bateria 3S: atenção a 10,8 V, crítico a 10,0 V, com histerese; não são limites certificados. O bit 4 do campo `battery_flags` indica queda momentânea superior a 0,40 V em relação ao valor filtrado anterior. O sketch de setup permite medir a média de 64 amostras antes da configuração original. Utilize apenas o divisor de tensão original, nunca conecte a bateria diretamente a A0.

### 2. Monitoramento temporal
O controlador registra o tempo transcorrido desde a marca temporal do ciclo anterior até o ponto imediatamente anterior à espera de 4000 µs, bem como o período observado. São enviados mínimo, máximo, média, quantidade de excedências de 4000 µs e máximo desvio absoluto do período nominal. O tempo medido inclui esperas de pulsos e instrumentação do ciclo anterior, portanto não é utilização exclusiva da CPU nem WCET. Os campos em µs são limitados a 32767 no pacote. A janela reinicia a cada 1000 ciclos, aproximadamente 4 s.

### 3. Vibrações
O modo experimental do sketch de calibração lê o acelerômetro em ±2 g, com DLPF configurado e intervalo nominal de 4 ms. Escolhemos o algoritmo incremental de Welford para calcular o RMS da componente alternada sem precisar armazenar todas as amostras do bloco na memória. Os indicadores de pico a pico são inteiros sem sinal; as unidades são contagens do sensor (16384 LSB/g nominal). O leitor externo grava timestamps para análise espectral. A FFT rejeita lacunas maiores que 1,5 vezes o intervalo mediano e interpola o pequeno jitter. O modo de diagnóstico não executa testes dos motores. Use uma fonte externa de vibração, sem hélices.

### 4. Telemetria
No controlador, são enviados pacotes tipo 1 a 10 Hz nominal, após o trecho de pulsos. No diagnóstico de vibração, os pacotes tipo 2 contêm amostras brutas e os tipo 3 contêm estatísticas e bateria. Considerando a memória disponível no Arduino Uno, limitamos a fila a quatro pacotes (120 bytes, além dos metadados). Quando a fila está cheia, novas mensagens são descartadas. `availableForWrite()` evita esperar por espaço serial. A transmissão UART ainda gera interrupções e pode afetar o tempo de execução. O checksum XOR é simples, não é CRC robusto. O buffer é volátil; não registra dados após desligamento.

## Arquivos modificados

### Firmware Arduino

| Arquivo | Funcionalidade |
|---|---|
| `YMFC-AL_Flight_controller.ino` | Controlador de voo original, acrescido do monitoramento da bateria, das estatísticas temporais do laço de controle e da transmissão de telemetria. |
| `YMFC-AL_esc_calibrate.ino` | Preserva as rotinas originais de calibração dos ESCs e acrescenta um modo experimental de aquisição e análise de vibrações nos três eixos do acelerômetro, com transmissão de dados e diagnóstico da bateria. |
| `YMFC-AL_setup.ino` | Mantém a configuração original do receptor e do sensor inercial, acrescentando a leitura média de 64 amostras do ADC para auxiliar na calibração da tensão da bateria. |

Cada sketch está em uma pasta independente e contém as próprias rotinas de diagnóstico. Assim, os três arquivos `.ino` podem ser compilados separadamente, sem um cabeçalho auxiliar. Caso os coeficientes de calibração sejam alterados, é necessário atualizar `DIAG_GAIN` e `DIAG_OFFSET` nos três sketches.

As rotinas originais foram mantidas no código. Os modos experimentais são habilitados por padrão em `Flight_controller` e `esc_calibrate`.

### Ferramentas auxiliares em Python

| Arquivo | Funcionalidade |
|---|---|
| `tools/calibrate_battery.py` | Calcula os coeficientes de calibração da tensão a partir de dois pares de medições do ADC e do multímetro. |
| `tools/telemetry_reader.py` | Recebe e decodifica os pacotes binários da comunicação serial, verifica o checksum e grava os dados em arquivos CSV. |
| `tools/vibration_analysis.py` | Processa as amostras do acelerômetro registradas em CSV e gera a análise espectral por FFT. |
| `README.md` | Documenta as melhorias, a organização dos arquivos, os procedimentos de bancada e as limitações da implementação. |

## Protocolo de comunicação

Optamos por transmitir os dados em formato binário para reduzir o volume de informações enviadas pela porta serial. A leitura e a conversão para CSV ficam a cargo do programa `tools/telemetry_reader.py`, o que facilita a análise dos dados no computador.

Cada pacote possui 30 bytes, organizados da seguinte forma:

| Campo | Tamanho | Função |
|---|---|---|
| Cabeçalho (`A5 5A`) | 2 bytes | Identifica o início do pacote |
| Tipo | 1 byte | Indica quais informações estão sendo transmitidas |
| Sequência | 2 bytes | Permite acompanhar a ordem dos pacotes |
| Dados | 24 bytes | Contém 12 campos de 16 bits |
| Checksum (XOR) | 1 byte | Auxilia na detecção de erros de transmissão |

Os valores de 16 bits são transmitidos em formato little-endian, e o checksum é calculado desde o campo de tipo até o último campo de dados. A numeração acompanha as tentativas de inclusão na fila de transmissão. Assim, quando encontramos uma lacuna na sequência, sabemos que pode ter ocorrido um descarte na fila ou uma perda durante a comunicação.

Para interpretar os dados, é importante lembrar que os ângulos são expressos em décimos de grau e a tensão em centivolts. Os nomes dos campos e a conversão dos contadores sem sinal estão definidos no leitor Python. No caso das vibrações, utilizamos o tempo fornecido por `micros()` (32 bits), considerando também o retorno do contador a zero durante o processamento para a FFT.

## Compilação e validação

Compilamos os três sketches originais e modificados separadamente para o Arduino Uno (ATmega328P). Também verificamos a execução dos códigos. A tabela apresenta a comparação do consumo de memória reportado na compilação.

| Arquivo | Flash antes → depois (bytes) | Variação | SRAM antes → depois (bytes) | Variação |
|---|---:|---:|---:|---:|
| ESC Calibrate | 13042 → 7648 | −41,36% | 1106 → 609 | −44,94% |
| Flight Controller | 12374 → 14766 | +19,33% | 495 → 831 | +67,88% |
| Setup | 19890 → 20308 | +2,10% | 515 → 515 | 0,00% |

No `ESC Calibrate`, a redução de memória pode ser explicada pelo modo de diagnóstico, que permite ao compilador eliminar rotinas originais não utilizadas nesse modo. No `Flight Controller`, o aumento era esperado devido às novas variáveis de monitoramento e ao buffer de telemetria. Já no `Setup`, a rotina de calibração da bateria acrescentou pouco código, sem alterar a alocação estática de SRAM.

Os três sketches ficaram dentro dos limites do Arduino Uno: 32256 bytes de Flash disponíveis para o programa e 2048 bytes de SRAM. O controlador modificado utiliza 14766 bytes de Flash e 831 bytes de SRAM estática, deixando 1217 bytes para as demais necessidades de memória durante a execução. A compilação não comprova, por si só, o cumprimento do período de controle de 4 ms nem a validação em voo.

## Considerações finais

Com essas quatro modificações, buscamos tornar o funcionamento do YMFC-AL mais fácil de acompanhar e analisar. A possibilidade de registrar os dados no computador permite estudar desde as oscilações da tensão da bateria até o comportamento temporal do controlador e as vibrações medidas pelo sensor.

Nesta etapa, optamos por manter a geração dos arquivos CSV no computador, utilizando apenas a comunicação binária no Arduino. O registro permanente de dados no microcontrolador e o escalonamento de tarefas em diferentes frequências ficaram fora do escopo da implementação. Também mantivemos os ganhos do PID e a sinalização original por LED, disponibilizando os novos estados da bateria pela telemetria.

A comparação do consumo de memória nos permitiu avaliar o impacto das alterações sobre os recursos do microcontrolador. A avaliação dos tempos de execução e a validação para voo permanecem fora dos resultados apresentados.
