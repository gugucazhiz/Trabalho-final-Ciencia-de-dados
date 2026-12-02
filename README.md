# Ranking dos Docentes da UFRN

Trabalho final de Ciência de Dados: um ranking público e auditável dos docentes do quadro permanente da UFRN, calculado só com **dados abertos oficiais** ([dados.ufrn.br](https://dados.ufrn.br) e páginas públicas do SIGAA).

Cada docente recebe uma nota de 0 a 100, de 1 a 5 estrelas e selos, a partir da atividade registrada em quatro dimensões:

| Dimensão | Peso | O que mede |
|---|---|---|
| Ensino | 35% | Avaliação discente (com amortecimento bayesiano) e carga didática |
| Pesquisa | 30% | Projetos, orientações de Iniciação Científica e liderança de grupo |
| Extensão | 20% | Ações coordenadas e discentes envolvidos |
| Transparência | 15% | Perfil público do SIGAA preenchido e Lattes atualizado |

As notas são **relativas ao próprio departamento** (winsorização + Min-Max por unidade), e o ranking considera afastamentos, licenças, cargos de direção/chefia e cessões. Toda nota pode ser decomposta indicador a indicador no site, na API e no app.

O ciclo atual (**2025.2**, janela 2023.1–2025.2) cobre **2.419 docentes**.

> O ranking **não** mede o mérito acadêmico completo: publicações, pós-graduação e qualidade científica não estão nos dados abertos. Os limites estão em [docs/02-metodologia.md](docs/02-metodologia.md#10-limitações-conhecidas).

## Arquitetura

```
dados.ufrn.br (CSV) ─┐
                     ├─► etl/ (Python) ─► data/curated/ ─┬─► web/  (site Next.js estático)
SIGAA (páginas pub.) ┘    identidade,       esquema       └─► api/  (FastAPI) ─► rankingapp/ (Flutter)
                          indicadores,      estrela                     │
                          score, curadoria  (sql/)                      └─► Postgres (relatos de alunos)
```

| Pasta | O que é |
|---|---|
| [etl/](etl/) | Pipeline Python/pandas: download com sha256, resolução de identidade entre datasets, indicadores, score, estrelas, selos e curadoria. Ver [etl/README.md](etl/README.md) |
| [sql/](sql/) | DDL PostgreSQL do esquema estrela (camadas `stg` → `core` → `dw`) |
| [data/](data/) | Base curada por ciclo (`curated/real` e `curated/simulada`), caches do SIGAA e manifesto dos arquivos brutos |
| [web/](web/) | Site Next.js 16 + Tailwind 4 exportado como estático ("Gazeta dos Docentes"). Ver [web/README.md](web/README.md) |
| [api/](api/) | API REST (FastAPI) do ranking e dos relatos anônimos de aprovação/reprovação. Ver [api/README.md](api/README.md) |
| [rankingapp/](rankingapp/) | App Flutter, versão mobile com o mesmo visual do site. Ver [rankingapp/README.md](rankingapp/README.md) |
| [docs/](docs/) | [Modelagem dimensional](docs/01-modelagem-dimensional.md) e [metodologia pública](docs/02-metodologia.md) |
| [entrega/](entrega/) | Apresentação (.pptx), gerador dos slides e script que empacota a entrega |
| [render.yaml](render.yaml) | Blueprint do Render: API + site estático |

## Como rodar

Requisitos: Python 3.11+, Node.js 24+ ([web/.nvmrc](web/.nvmrc)) e, para o app, Flutter.

### 1. ETL

```bash
cd etl
pip install -r requirements.txt
python -m pytest                                  # regras de negócio, cenários e contrato CSV x DDL

python -m ranking_etl.pipeline --fonte simulada   # offline, com docentes fictícios
python -m ranking_etl.pipeline --fonte real       # baixa ~800 MB do dados.ufrn.br na 1ª vez (cache em data/raw/real)
```

A base curada já está versionada em `data/curated/`, então o passo 1 é opcional para ver o site ou a API.

### 2. Site

```bash
cd web
npm install
npm run dev       # copia os dados do ETL para public/data e sobe em http://localhost:3000
npm run build     # gera out/ (site estático)
npm test
```

### 3. API

```bash
cd api
pip install -r requirements-dev.txt
uvicorn app.main:app --reload     # http://localhost:8000/docs
python -m pytest
```

Sem `DATABASE_URL`, os relatos usam um SQLite local (`relatos-dev.db`). No Render, sem essa variável, os relatos ficam indisponíveis (503) e o ranking continua no ar.

### 4. App

```bash
cd rankingapp
flutter pub get
flutter run                                              # usa a API do Render
flutter run --dart-define=API_URL=http://10.0.2.2:8000   # API local no emulador Android
```

## Configuração

Copie [.env.example](.env.example) para `.env` (não versionado):

| Variável | Uso |
|---|---|
| `DATABASE_URL` | Postgres (Supabase, *Session pooler*) onde a API guarda os relatos |
| `RELATOS_SAL` | Sal secreto dos hashes de dispositivo e IP. Não troque depois de publicado |
| `NEXT_PUBLIC_API_URL` | URL da API usada pelo site (padrão: a do Render) |

## Publicar um ciclo novo

```bash
python -m ranking_etl.pipeline --fonte real   # dentro de etl/
python api/sincronizar_dados.py               # copia ranking e disciplinas para api/dados/
git add data etl/curadoria api/dados
git commit -m "dados: ciclo <AAAAP>"
git push                                      # o Render publica API e site de novo
```

## Curadoria de identidades

Os datasets identificam o docente de formas diferentes (`siape`, `id_docente`, `id_servidor`, nome). A regra é: **atribuir produção à pessoa errada é pior do que não atribuir.** O que a máquina não resolve com segurança fica pendente e não pontua até ser confirmado:

1. **Automático:** `python -m ranking_etl.verificacao` confere os candidatos nas páginas públicas do SIGAA.
2. **Humano:** preencha `data/curated/real/ciclo_<AAAAP>/revisao_pendencias.xlsx` e importe com `python -m ranking_etl.curadoria importar <planilha>`.
3. Rode o pipeline de novo.

As decisões ficam em `etl/curadoria/*.csv`, com quem decidiu, quando e por quê, e devem ser versionadas.

## Relatos de estudantes

Estudantes podem informar, anonimamente, se foram aprovados ou reprovados numa disciplina que o docente lecionou. Os relatos **não entram na nota**: aparecem só no detalhe do docente e nos filtros. O servidor guarda apenas hashes salgados do identificador do dispositivo e do IP, com limite de envios por hora.

## Dados e privacidade

Todos os dados usados (SIAPE, nome, lotação, perfis do SIGAA) são públicos. Da página do SIGAA, só os campos de transparência são coletados (sem seguidores, visualizações ou LinkedIn). Os CSVs brutos do dados.ufrn.br ficam fora do Git por tamanho; o pipeline baixa de novo e confere o sha256 de cada arquivo com [data/raw/real/manifesto.json](data/raw/real/manifesto.json), então o mesmo código com os mesmos arquivos gera o mesmo resultado.

## Documentação

- [Metodologia](docs/02-metodologia.md): fontes, indicadores, tratamento estatístico, situações funcionais, estrelas, selos e como refazer a nota de um docente.
- [Modelagem dimensional](docs/01-modelagem-dimensional.md): camadas, esquema estrela e decisões de modelagem.
- [ETL](etl/README.md) · [API](api/README.md) · [Site](web/README.md) · [App](rankingapp/README.md)
