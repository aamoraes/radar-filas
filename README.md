# radar-filas

Histórico de espera das atrações dos parques de Orlando usado pelo Radar Orlando.

- A cada 30 minutos, das 7h às 23h de Orlando, o GitHub Actions lê as esperas ao vivo e soma no balde da hora (`dados/espera.json`).
- Formato: `parques.<parque>.<atração>.s` (soma dos minutos) e `.c` (número de leituras), por hora, das 07h às 23h.
- Dados ao vivo: Powered by [Queue-Times.com](https://queue-times.com/).
