# Amazon Bestsellers Analyzer (Fullstack Local)

Projeto fullstack local para analisar livros mais vendidos da Amazon a partir de um CSV, com backend em Python (FastAPI), persistencia em SQLite e frontend em HTML/CSS/JS com graficos interativos.

## Stack

- Python + Pandas (processamento dos dados)
- FastAPI (API backend)
- SQLite (persistencia local)
- HTML/CSS/JavaScript + Chart.js (interface)

## Funcionalidades da v1

- Dashboard geral com KPIs
- Ranking de autores
- Analise por genero
- Tendencia anual
- Banco local sincronizado com o CSV em toda execucao

## Estrutura

- `start.py`: codigo ativador unico
- `main.py`: backend FastAPI e endpoints
- `bestsellers.csv`: dataset local
- `bestsellers.db`: banco SQLite gerado automaticamente
- `web/index.html`: pagina principal
- `web/styles.css`: estilos
- `web/app.js`: consumo da API e graficos
- `analyzer.py`: script legado de analise via terminal

## Como rodar localmente

1. Instale as dependencias:

```bash
pip install -r requirements.txt
```

2. Rode o ativador unico:

```bash
python start.py
```

No Windows, se o comando `python` nao estiver disponivel, use:

```bash
py start.py
```

A aplicacao abre automaticamente em uma porta local livre entre `8000` e `8100` (exemplo: `http://127.0.0.1:8001`).

## Endpoints principais

- `GET /api/overview`
- `GET /api/top-authors?limit=10`
- `GET /api/genre-analysis`
- `GET /api/yearly-trend`

## Observacoes

- O projeto nao usa Streamlit.
- O backend le apenas o arquivo local `bestsellers.csv`.
- A cada execucao, os dados do CSV sao sincronizados no banco SQLite para manter previsibilidade.
