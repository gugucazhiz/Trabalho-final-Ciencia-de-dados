# Ranking dos Docentes da UFRN — projeto

Repositório: `github.com/gugucazhiz/Trabalho-final-Ciencia-de-dados`. Os dados dos docentes usados aqui
(SIAPE, nome, lotação, perfis do SIGAA) são públicos e de livre acesso, e ficam versionados junto com o código:
base curada (`data/curated/`), curadoria (`etl/curadoria/`) e caches do SIGAA (`data/raw/real/sigaa_*`).

| Pasta | O que é |
|---|---|
| `docs/` | `01-modelagem-dimensional.md` (banco/esquema estrela) e `02-metodologia.md` (metodologia pública) |
| `sql/` | DDL PostgreSQL do esquema estrela |
| `etl/` | Pipeline Python: download do dados.ufrn.br, ligação de identidades, indicadores, score, curadoria. Ver `etl/README.md` |
| `etl/curadoria/` | Decisões de vínculo já tomadas (manuais e confirmadas pelo SIGAA). **Versionar e não apagar** |
| `web/` | Site Next.js. Ver `web/README.md` |
| `api/` | API REST (FastAPI) do ranking e dos relatos de aprovação (Postgres/Supabase). Ver `api/README.md` |
| `rankingapp/` | App Flutter (versão mobile, mesmo visual do site). Ver `rankingapp/README.md` |
| `render.yaml` | Deploy no Render da API e do site estático (New → Blueprint) |
| `data/raw/real/sigaa_perfis/` | Cache dos perfis públicos do SIGAA (só os campos de transparência). Evita repetir uma coleta de ~1 h |

## Do zero ao site rodando

Requisitos: Python 3.11+ e Node.js 24+ (`web/.nvmrc`).

```bash
# 1. ETL: baixa ~800 MB do dados.ufrn.br na primeira vez (cache em data/raw/real)
cd etl
pip install -r requirements.txt
python -m pytest                       # 94 testes
python -m ranking_etl.pipeline --fonte real

# 2. Site
cd ../web
npm install
npm run dev                            # http://localhost:3000
```

Sem internet, `python -m ranking_etl.pipeline --fonte simulada` roda tudo com dados fictícios.

## Publicar um ciclo novo (API e site no Render)

```bash
python api/sincronizar_dados.py        # copia o ranking do ciclo mais recente para api/dados/
git add data etl/curadoria api/dados && git commit -m "dados: ciclo <AAAAP>" && git push
```

O Render publica a API e o site de novo. Só os CSVs brutos do dados.ufrn.br (`data/raw/real/<dataset>/`,
~800 MB, alguns acima do limite de 100 MB do GitHub) ficam fora do Git: o pipeline baixa de novo e confere
o sha256 de cada arquivo com `data/raw/real/manifesto.json`.

## Fluxo de curadoria

1. **Confirmação automática:** `python -m ranking_etl.verificacao` confere as pendências nas páginas públicas do SIGAA, a ~1 req/s.
2. **Revisão humana:** preencha `data/curated/real/ciclo_<AAAAP>/revisao_pendencias.xlsx` e importe com `python -m ranking_etl.curadoria importar <planilha>`.
3. **Recálculo:** rode o pipeline de novo.

Detalhes em `etl/README.md`.

Decisões de curadoria (`etl/curadoria/*.csv`) e a planilha preenchida devem ir para o Git: é o histórico de quem decidiu o quê.
