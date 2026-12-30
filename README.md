# radar-filas

Robôs gratuitos do Radar Orlando (GitHub Actions). O site recebe estes dados uma vez por dia, pela tarefa "Radar: dados do GitHub para o site".

| Robô | Quando | Arquivo |
|---|---|---|
| Filas por horário | a cada 5 min, 7h–23h de Orlando | `dados/espera.json` |
| Hotéis e casas (Nuitée) | todo dia | `nt/hs.json`, `nt/hoteis/*.jpg` |
| Disponibilidade das datas pedidas pelos clientes | quando chegam pedidos e a cada 6 h | `disp/*.json` (pedidos em `pedidos/pedidos.json`) |
| Conferência de links e ofertas vencidas | todo dia, depois do backup | `relatorios/links.json` |
| Backup do site | todo dia (pela tarefa do Claude) | `site/index.html`, `site/dados.json` |

A chave da Nuitée fica só no secret `NUITEE_KEY` do repositório. Esperas ao vivo: Powered by [Queue-Times.com](https://queue-times.com/).
