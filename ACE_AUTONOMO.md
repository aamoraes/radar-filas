# ACE Radar Invest — coleta diaria de imoveis

A branch propoe uma checagem diaria das bases Zillow, Realtor.com e Census. As fontes podem publicar dados mensais ou semanais; `ace_imoveis.py` registra o timestamp da consulta e conserva a referencia real de cada serie.

- `mercado.py` continua sendo o coletor das fontes.
- `ace_imoveis.py` executa o coletor em arquivo temporario, valida a cobertura e nao substitui uma base boa por falhas de rede.
- `mercado/mercado.json` mantem o formato existente e preserva o ultimo backtest.
- `mercado/ace_diario.json` oferece resumo factual e rastreabilidade, sem LLM e sem custos de API.
- `backtest.py` continua a rodar **segunda-feira**, para evitar trabalho repetido sem nova serie.
- Filas ao vivo e historico mantem seus workflows atuais e nao foram alterados.

Seguranca: nunca colocar dados pessoais ou chaves aqui (repositório publico).
Os dados novos ficam disponiveis no GitHub apos merge e execucao do robô; nao alteram automaticamente a hospedagem independente do site.

## Validar sem rede
`python3 -m unittest discover -s tests -v`

## Validar manualmente apos merge
No GitHub Actions, rodar `Mercado imobiliário | ACE autônomo (diário)` com `workflow_dispatch`, inspecionar `mercado/ace_diario.json` e comparar com o ultimo JSON.
