# Ranking dos Docentes da UFRN — projeto

Material de uso interno do grupo. O código não contém dados pessoais, mas os arquivos em
`etl/curadoria/` e `data/raw/real/sigaa_perfis/` têm SIAPEs e informações de perfis públicos.
Não repasse para fora do grupo.

| Pasta | O que é |
|---|---|
| `docs/` | `01-modelagem-dimensional.md` (banco/esquema estrela) e `02-metodologia.md` (metodologia pública) |
| `sql/` | DDL PostgreSQL do esquema estrela |
| `etl/` | Pipeline Python: download do dados.ufrn.br, ligação de identidades, indicadores, score, curadoria. Ver `etl/README.md` |
| `etl/curadoria/` | Decisões de vínculo já tomadas (manuais e confirmadas pelo SIGAA). **Versionar e não apagar** |
| `web/` | Site Next.js. Ver `web/README.md` |
| `api/` | API REST (FastAPI, somente leitura) sobre o ranking público. Ver `api/README.md` |
| `render.yaml` | Deploy no Render da API e do site estático (New → Blueprint) |
| `data/raw/real/sigaa_perfis/` | Cache dos perfis públicos do SIGAA (só os campos de transparência). Evita repetir uma coleta de ~1 h |

## Do zero ao site rodando

Requisitos: Python 3.11+ e Node.js 20+.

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
git add api/dados && git commit -m "dados: ciclo <AAAAP>" && git push
```

O Render publica a API e o site de novo a partir desse arquivo. A pasta `data/` e `etl/curadoria/`
não vão para o Git (têm SIAPEs): a curadoria circula entre o grupo pelo zip do projeto.

## Fluxo de curadoria

1. **Confirmação automática:** `python -m ranking_etl.verificacao` confere as pendências nas páginas públicas do SIGAA, a ~1 req/s.
2. **Revisão humana:** preencha `data/curated/real/ciclo_<AAAAP>/revisao_pendencias.xlsx` e importe com `python -m ranking_etl.curadoria importar <planilha>`.
3. **Recálculo:** rode o pipeline de novo.

Detalhes em `etl/README.md`.

Recomendação: em vez de trocar zips, coloquem este projeto num repositório Git privado. O `.gitignore` já exclui os dados brutos e as dependências.
