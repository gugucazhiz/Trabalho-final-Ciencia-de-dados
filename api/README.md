# API REST — Ranking dos Docentes da UFRN

API somente leitura (FastAPI) que serve o ranking público gerado pelo ETL. Os dados ficam em memória, carregados de `dados/ranking_publico.json.gz` (~0,6 MB). Não há banco, e curadoria, pendências e dados brutos não entram aqui.

Documentação interativa: `/docs` (Swagger) e `/redoc`.

## Endpoints

| Método e rota | O que retorna |
|---|---|
| `GET /health` | Status, ciclo e nº de docentes |
| `GET /ciclo` | Janela, períodos, data de geração |
| `GET /metodologia` | Pesos, faixas de estrelas, indicadores, selos, situações |
| `GET /qualidade` | Relatório de qualidade (vínculos, pendências, flags) |
| `GET /docentes` | Ranking com filtros `q`, `centro`, `unidade`, `estrelas` (repetível), `selo`, `situacao`, `elegivel`, `ordem` (`score`, `ensino`, `pesquisa`, `extensao`, `digital`, `nome`), `limit` (≤ 500) e `offset` |
| `GET /docentes/estatisticas` | Total, mediana, % com 4–5 estrelas, distribuição e média por dimensão da seleção |
| `GET /docentes/{siape}` | Docente com a decomposição completa da nota (`componentes`) |
| `GET /centros` · `GET /centros/{id}` | Centros com estatísticas; o detalhe inclui os departamentos |
| `GET /unidades?centro=` · `GET /unidades/{id}` | Departamentos com estatísticas; o detalhe inclui o ranking interno |

Exemplo: `GET /docentes?centro=442&estrelas=4&estrelas=5&ordem=pesquisa&limit=10`

Na ordenação, elegíveis vêm antes dos cedidos, e quem não tem a dimensão (NULL) vai para o fim, como no site.

## Rodar localmente

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload      # http://localhost:8000/docs
python -m pytest
```

## Atualizar os dados para um novo ciclo

```bash
python sincronizar_dados.py        # copia o ciclo mais recente de data/curated/real
```

Depois, faça commit de `dados/ranking_publico.json.gz` e o Render publica de novo.

## Deploy no Render

O `render.yaml` na raiz do repositório define o serviço (plano free, `rootDir: api`). No Render: **New → Blueprint**, selecione o repositório, e pronto. Variável opcional: `CORS_ORIGINS` (lista separada por vírgula; padrão `*`).

O plano free hiberna após ~15 min sem acesso; a primeira requisição depois disso leva ~30–60 s.
