# ETL — Ranking dos Docentes da UFRN

Pipeline em Python/pandas que baixa os dados abertos do `dados.ufrn.br`, resolve a identidade dos docentes entre datasets, calcula os indicadores e grava a base curada no formato do esquema estrela (`../sql/001_schema_dw.sql`).

Metodologia: [`../docs/02-metodologia.md`](../docs/02-metodologia.md). Modelagem: [`../docs/01-modelagem-dimensional.md`](../docs/01-modelagem-dimensional.md).

## Uso

```bash
pip install -r requirements.txt

# Offline, com dados sintéticos (mesmos cabeçalhos do portal, pessoas fictícias)
python -m ranking_etl.pipeline --fonte simulada

# Dados reais: baixa ~600 MB na 1ª vez (cache em data/raw/real) e usa os perfis do SIGAA em cache
python -m ranking_etl.pipeline --fonte real
python -m ranking_etl.pipeline --fonte real --coletar-digital   # (re)coleta perfis: ~1 h, 1 req/s

python -m pytest          # regras de negócio, cenários plantados e contrato CSV x DDL
```

## Saída: `data/curated/<fonte>/ciclo_<AAAAP>/`

| Arquivo | Conteúdo |
|---|---|
| `tabelas/core.*.csv`, `tabelas/dw.*.csv` | Uma tabela por tabela do DDL, com as mesmas colunas na mesma ordem (carregável com `COPY`) |
| `ranking_publico.json` | Documento completo: ranking, notas, selos e decomposição de cada nota (download/auditoria) |
| `web/ranking_resumo.json` | Índice leve para a aplicação web (sem decomposição) |
| `web/docentes/<siape>.json` | Detalhe de um docente com a decomposição, carregado sob demanda |
| `disciplinas.json` | Disciplinas que cada docente lecionou na janela (`turmas` + `componentes-curriculares`), para os relatos de aprovação dos estudantes. Não entra no score |
| `relatorio_qualidade.json` | Taxas de vínculo por dataset, pendências por motivo, flags e distribuição das notas |

## Módulos

| Módulo | Responsabilidade |
|---|---|
| `fontes.py` | API CKAN, download com cache e manifesto sha256 |
| `limpeza.py` | Leitura padronizada, normalização de nomes e datas |
| `unidades.py` | Hierarquia departamento → centro (com reconstrução de unidades ausentes) e grupos de normalização |
| `identidade.py` | Crosswalk `siape` × `id_docente` × `id_servidor` × nome, com quarentena |
| `situacao.py` | Afastamentos, licenças, gestão, cessão → flags e semestres disponíveis |
| `indicadores.py` | Fatos de base e indicadores brutos por dimensão |
| `score.py` | Winsorização, Min-Max por grupo, pesos, estrelas, selos e confiança |
| `digital.py` | Coletor e parser da página pública do SIGAA (minimização LGPD) |
| `simulador.py` | Gera um portal sintético com casos difíceis plantados |
| `disciplinas.py` | Disciplinas lecionadas por docente (lista para os relatos de aprovação) |
| `saida.py` / `pipeline.py` | SCD2, montagem das tabelas e orquestração |

## Curadoria

Vínculos que a máquina não resolve com segurança vão para `core.vinculo_pendente` e não pontuam. Cada execução gera `revisao_pendencias.xlsx` na pasta do ciclo, com uma linha por decisão, até 3 candidatos sugeridos e a prioridade.

1. Abra a planilha e preencha só as colunas amarelas da aba **Revisao** (Decisão, SIAPE se "Outro", Justificativa, Revisado por). As colunas cinza conferem o SIAPE escolhido contra o cadastro.
2. Importe as decisões:
   ```bash
   python -m ranking_etl.curadoria importar ../data/curated/real/ciclo_20252/revisao_pendencias.xlsx
   ```
   Isso grava `curadoria/vinculos_manuais.csv` (vínculos) e `curadoria/descartes.csv` ("não é docente do quadro"). SIAPE fora do quadro ou ausente é recusado e listado.
3. Rode o pipeline de novo. Os vínculos manuais têm precedência sobre todas as regras automáticas, valem também para ações de extensão e aparecem com método `MANUAL`. As pendências descartadas ficam como `DESCARTADO` e saem da planilha.

**Confirmação automática pelo SIGAA** (antes da revisão humana):
```bash
python -m ranking_etl.verificacao    # ~1 req/s às páginas públicas dos candidatos, com cache
python -m ranking_etl.pipeline --fonte real
```
Grava `curadoria/evidencias_sigaa.csv` (toda checagem: candidato, registros encontrados/total, resultado) e `curadoria/vinculos_sigaa.csv` (vínculos com um único candidato CONFIRMADO). Na execução seguinte eles entram com o método `CONFIRMADO_SIGAA`, candidatos CONTRADITOS somem da planilha e os demais mostram a evidência.

A planilha nunca é sobrescrita se estiver aberta ou tiver decisões não importadas. Nesse caso o pipeline grava `revisao_pendencias_<data-hora>.xlsx`.

Uma decisão nova sobre o mesmo registro substitui a anterior. Os dois CSVs guardam quem decidiu, quando e por quê, e devem ser versionados.
