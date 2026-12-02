# API REST — Ranking dos Docentes da UFRN

API (FastAPI) que serve o ranking público gerado pelo ETL e recebe os **relatos anônimos de aprovação/reprovação** dos estudantes.

- **Ranking:** em memória, carregado de `dados/ranking_publico.json.gz` e `dados/disciplinas.json.gz` (gerados pelo ETL). Curadoria e dados brutos não entram aqui.
- **Relatos:** Postgres (Supabase) via `DATABASE_URL`. Sem essa variável, usa um SQLite local (`relatos-dev.db`), bom para desenvolvimento. Se o banco cair, o ranking continua no ar e só os relatos respondem 503.
- Os relatos **não entram no score**: só aparecem no detalhe, nos agregados e nos filtros.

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
| `GET /docentes/{siape}/disciplinas` | Disciplinas lecionadas na janela, com aprovados/reprovados de cada uma e o relato do próprio dispositivo (cabeçalho `X-Dispositivo`) |
| `PUT /docentes/{siape}/disciplinas/{id}/relato` | Corpo `{"resultado": "APROVADO" \| "REPROVADO"}` e cabeçalho `X-Dispositivo: <uuid>`. Um por dispositivo e disciplina; enviar de novo troca |
| `DELETE /docentes/{siape}/disciplinas/{id}/relato` | Apaga o relato do próprio dispositivo |
| `GET /relatos/resumo` | Taxa de aprovação relatada de cada docente com relatos |
| `GET /disciplinas?q=` · `GET /disciplinas/{id}` | Busca de disciplinas lecionadas e os docentes de cada uma |

Filtros novos em `/docentes` e `/docentes/estatisticas`: `disciplina` (id), `aprovacao_min`, `aprovacao_max` (0–100), `relatos_min` e `ordem=aprovacao`. Cada docente da lista traz `relatos: {aprovados, reprovados, total, taxa_aprovacao}`.

Exemplo: `GET /docentes?centro=442&estrelas=4&estrelas=5&ordem=pesquisa&limit=10`

## Relatos: anonimato e limites

- O app gera um UUID aleatório por dispositivo; o servidor guarda só `sha256(RELATOS_SAL + uuid)`. O IP também só é guardado como hash.
- Limite: 20 envios por hora por dispositivo e 30 por IP (`RELATOS_LIMITE_HORA_DISPOSITIVO`, `RELATOS_LIMITE_HORA_IP`). Acima disso, HTTP 429.
- A tabela `relatos_aprovacao` é criada automaticamente na primeira inicialização.

Na ordenação, elegíveis vêm antes dos cedidos, e quem não tem a dimensão (NULL) vai para o fim, como no site.

## Rodar localmente

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload      # http://localhost:8000/docs (relatos num SQLite local)
DATABASE_URL=postgresql://... uvicorn app.main:app   # contra o Supabase
python -m pytest
```

## Atualizar os dados para um novo ciclo

```bash
python sincronizar_dados.py        # copia ranking e disciplinas do ciclo mais recente de data/curated/real
```

Depois, faça commit de `dados/*.json.gz` e o Render publica de novo.

## Deploy no Render

O `render.yaml` na raiz do repositório define o serviço (plano free, `rootDir: api`). Variáveis:

| Variável | O que é |
|---|---|
| `DATABASE_URL` | **Obrigatória para os relatos.** URI do Postgres do Supabase em *Connect → Session pooler* (`postgresql://postgres.<ref>:<senha>@aws-…pooler.supabase.com:5432/postgres`). O host direto do Supabase é só IPv6, que o Render não alcança |
| `RELATOS_SAL` | Sal dos hashes; o Blueprint gera um valor aleatório. Não troque depois, ou os dispositivos perdem o vínculo com os próprios relatos |
| `CORS_ORIGINS` | Origens permitidas, separadas por vírgula (padrão `*`) |

O plano free hiberna após ~15 min sem acesso; a primeira requisição depois disso leva ~30–60 s.
