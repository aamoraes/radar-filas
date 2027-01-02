# radar-filas

Robô gratuito do Radar Orlando (GitHub Actions): mede as filas de 11 parques a cada 5 minutos, das 7h à meia-noite de Orlando (`medir.py`). Cada execução mede por até 5h20, e a seguinte já fica na fila.

| Arquivo | O que guarda |
|---|---|
| `historico/AAAA/MM/DD/HH.json` | Cada leitura com data e hora de Orlando, e o clima da hora. Número = espera em minutos; `-1` = fechada |
| `historico/AAAA/MM/DD/dia.json` | Horário do parque, eventos e preços de fura-fila do dia |
| `historico/atracoes.json` | Número da atração → parque, nome e área |
| `dados/espera.json` | Média por hora que o site lê (soma dos minutos `s` e número de leituras `c`, das 07h às 23h) |
| `dados/agora.json` | Última foto das filas (`agora.py`) |

O histórico detalhado começa em 02/01/2027. Antes disso só existe a média de `espera.json`. `coleta.py` é a versão antiga, sem uso.

Este repositório é público e guarda só dados públicos dos parques. Nada de clientes aqui.

Esperas ao vivo: Powered by [Queue-Times.com](https://queue-times.com/).

Horários, eventos e fura-fila: [ThemeParks.wiki](https://themeparks.wiki/). Clima: National Weather Service (EUA).
