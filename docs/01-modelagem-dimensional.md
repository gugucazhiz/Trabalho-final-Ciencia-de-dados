# Etapa 1 — Modelagem Dimensional

> **Revisão após a Etapa 2 (perfilamento completo dos dados reais).** O DDL em `sql/` já reflete estas mudanças:
> - **Pesquisa:** `projetos-de-pesquisa` deixa o coordenador vazio em 99,7% das linhas e termina em 2019. Por isso `fato_participacao_pesquisa` e `dim_projeto_pesquisa` foram substituídos por `fato_carteira_pesquisa`, que guarda as contagens por docente do dataset `pesquisadores`.
> - **Componentes curriculares:** `dim_componente_curricular` saiu. O `id_componente` ficou como dimensão degenerada em `fato_avaliacao_turma`.
> - **Fatos de base:** ganharam `sk_ciclo` na chave (fotografia imutável por ciclo). `fato_avaliacao_turma` ganhou `n_efetivo`.
> - **Situação funcional:** `dim_situacao_funcional` ganhou `flag_licenca_prolongada` (gestante, adotante, saúde). `fato_ranking_docente` ganhou `semestres_disponiveis`.
> - **Estatísticas de normalização:** `fato_estatistica_grupo` ganhou `nivel_normalizacao` na chave, porque o mesmo id pode ser população de UNIDADE e de CENTRO.
> - **Hipótese corrigida (§3.3):** substitutos, temporários e visitantes **estão** em `docentes`. As avaliações sem vínculo vêm de ex-docentes e aposentados.
> - **Unidades:** o dataset `unidades` não traz vários departamentos (ex.: id 52). Eles são reconstruídos a partir de `id_unidade_responsavel` e dos caminhos de hierarquia.
> - **Matrículas:** `matriculas-componentes` tem **uma linha por unidade avaliativa**, não por aluno. A taxa de resposta usa alunos distintos.

> DDL completo: [`sql/001_schema_dw.sql`](../sql/001_schema_dw.sql) (PostgreSQL 15+).
> Os esquemas dos datasets foram lidos direto da API CKAN do `dados.ufrn.br` em 01/12/2026, e as hipóteses de ligação de chaves foram testadas com dados reais (seção 3.3).

## 1. Arquitetura em camadas

```
dados.ufrn.br (CSV ;)          stg.*                 core.*                         dw.*
┌──────────────────┐     ┌──────────────┐     ┌────────────────────────┐     ┌──────────────────────┐
│ docentes         │     │ cópia fiel,  │     │ docente_mestre (siape) │     │ dim_* (estrela)      │
│ avaliacoes-...   │ ──► │ tudo texto,  │ ──► │ xref_identificador     │ ──► │ fato_* base          │
│ turmas ...       │     │ + hash/data  │     │ vinculo_pendente       │     │ fato_ranking_docente │
└──────────────────┘     └──────────────┘     └────────────────────────┘     └──────────────────────┘
                                               resolução de identidade         consumo pela aplicação
```

- **stg**: espelho dos CSVs, sem regra de negócio. Guarda o `sha256` de cada arquivo para que o ciclo seja reproduzível.
- **core**: onde se resolve **quem é quem**. É a camada que trata o problema `id_servidor` × `id_docente` × homônimos.
- **dw**: esquema estrela. A aplicação web só lê daqui.

## 2. Esquema estrela

```mermaid
erDiagram
    dim_docente ||--o{ fato_ranking_docente : ""
    dim_unidade ||--o{ fato_ranking_docente : "lotação"
    dim_situacao_funcional ||--o{ fato_ranking_docente : "flags"
    dim_ciclo_apuracao ||--o{ fato_ranking_docente : ""
    dim_faixa_classificacao ||--o{ fato_ranking_docente : "estrelas"
    dim_metodologia ||--o{ dim_ciclo_apuracao : "versão"
    dim_metodologia ||--o{ dim_faixa_classificacao : ""
    dim_metodologia ||--o{ dim_indicador : ""
    fato_ranking_docente ||--o{ fato_score_componente : "decomposição"
    dim_indicador ||--o{ fato_score_componente : ""
    fato_ranking_docente ||--o{ bridge_ranking_selo : ""
    dim_selo ||--o{ bridge_ranking_selo : ""
    dim_ciclo_apuracao ||--o{ fato_estatistica_grupo : "min/max usados"

    dim_docente ||--o{ fato_avaliacao_turma : ""
    dim_periodo_letivo ||--o{ fato_avaliacao_turma : ""
    dim_componente_curricular ||--o{ fato_avaliacao_turma : ""
    dim_docente ||--o{ fato_participacao_pesquisa : ""
    dim_projeto_pesquisa ||--o{ fato_participacao_pesquisa : ""
    dim_docente ||--o{ fato_orientacao_ic : ""
    dim_docente ||--o{ fato_participacao_extensao : ""
    dim_acao_extensao ||--o{ fato_participacao_extensao : ""
    dim_docente ||--o{ fato_presenca_digital : ""
    dim_fonte_digital ||--o{ fato_presenca_digital : ""
```

### 2.1 Fatos

| Fato | Grão | Papel |
|---|---|---|
| **`fato_ranking_docente`** | docente × ciclo de apuração | Fato central. Guarda N_Ensino, N_Pesquisa, N_Extensão, N_Digital, os **pesos efetivos**, score, estrelas, posições e índice de confiança. |
| `fato_score_componente` | docente × ciclo × indicador | Decomposição: valor bruto → tratado → min/max do grupo → normalizado → pontos somados. Alimenta o modal "Como essa nota foi calculada". |
| `fato_estatistica_grupo` | ciclo × grupo de normalização × indicador | Min, max, média, p05 e p95 usados. Com ela, qualquer pessoa consegue refazer a conta. |
| `bridge_ranking_selo` | docente × ciclo × selo | Selos são N:N, por isso ficam numa bridge, não em colunas. |
| `fato_avaliacao_turma` | docente × turma | Notas dos discentes, respondentes, matriculados, taxa de resposta, prior do departamento e **nota amortecida**. |
| `fato_participacao_pesquisa` | docente × projeto × papel | Coordenação ou participação em projetos de pesquisa. |
| `fato_orientacao_ic` | docente × bolsista × cota | Orientações de Iniciação Científica. |
| `fato_participacao_extensao` | docente × ação | Coordenação de ações de extensão, com a confiança do vínculo. |
| `fato_presenca_digital` | docente × fonte × data de coleta | Snapshot periódico de perfis públicos. |

### 2.2 Dimensões

| Dimensão | Tipo | Observação |
|---|---|---|
| `dim_docente` | **SCD2** | Lotação, formação e classe mudam com o tempo. Um ranking de 2024 precisa mostrar o departamento de 2024. Guarda os três identificadores: `siape`, `id_servidor` e `id_docente_sigaa`. |
| `dim_unidade` | SCD1 | Hierarquia departamento → centro achatada a partir de `unidades.hierarquia`. `id_grupo_normalizacao` diz em qual grupo o Min-Max é feito. |
| `dim_situacao_funcional` | Junk | Combinações das flags afastado/gestão/cedido/ingresso recente → `flag_elegivel_ranking`. |
| `dim_metodologia` | Versionada | Pesos, `k` bayesiano, percentis de winsorização e janela de anos ficam **no banco**. Um `CHECK` garante que a soma dos pesos é 1. |
| `dim_faixa_classificacao` | Versionada | Faixas de estrelas por versão. Mudar a régua gera uma nova versão e não reescreve o passado. |
| `dim_ciclo_apuracao` | — | Cada publicação é imutável: guarda a versão da metodologia, o commit do ETL e o hash dos insumos. |
| `dim_indicador` | — | Catálogo de indicadores por dimensão, com peso interno, dataset de origem e texto explicativo. |
| `dim_periodo_letivo`, `dim_componente_curricular`, `dim_projeto_pesquisa`, `dim_acao_extensao`, `dim_selo`, `dim_fonte_digital` | Conformadas | — |

**Decisão de modelagem — NULL ≠ zero.** Quando uma dimensão do score não se aplica (por exemplo, Ensino de um docente afastado para doutorado), `n_ensino` fica `NULL`. O peso dela é redistribuído entre as demais, proporcionalmente, e os pesos usados ficam gravados em `peso_ef_*`. Isso implementa a regra de exceção sem inventar nota.

## 3. Resolução de chaves (o problema central)

### 3.1 O que cada dataset realmente usa para identificar o docente

Cabeçalhos lidos dos CSVs oficiais:

| Dataset | Identificador do docente | Risco |
|---|---|---|
| `docentes` | **`siape`** | — (cadastro-base) |
| `pessoas` (servidores) | `siape` | — (inclui aposentados) |
| `turmas` | `siape`, `matricula_docente_externo` | Uma linha por **docente × turma** (até 37 docentes numa turma em 2025.2) |
| `avaliacoes-de-docencia` | **`id_docente`** (id interno SIGAA) + `nome_docente` + `id_turma` | Sem siape |
| `orientacoes-docentes` | `id_docente` + `nome_docente` | Sem siape |
| `pesquisadores` | **`id_servidor`** | Sem siape |
| `bolsistas-de-iniciacao-cientifica` | `id_orientador` (= `id_servidor`) + `orientador` | Sem siape |
| `projetos-de-pesquisa` | `id_coordenador` (= `id_servidor`) + `coordenador` | Campos **frequentemente vazios** |
| `grupos-de-pesquisa` | `id_coordenador` (= `id_servidor`) | — |
| `projetos-de-ensino` | **`siape` + `id_coordenador`** | ⭐ Ponte `id_servidor` ↔ `siape` |
| `atividades-de-extensao` | **só `coordenador` (nome)** + `id_unidade` | ⚠️ Homônimos |
| `indicadores-de-pesquisa` | `siape` + `docente` | — |
| `funcoes`, `ausencias`, `solicitacoes-de-afastamentos` | `siape` | Fonte das flags de exceção |

Conclusão: existem **três espaços de chave** (`siape`, `id_servidor`, `id_docente`) e **um dataset identificado só por nome** (extensão).

### 3.2 Estratégia: chave canônica + crosswalk + cascata de confiança

1. **Chave canônica = `siape`** (`core.docente_mestre`). Na estrela, todo fato aponta para `sk_docente` (surrogate). Chave natural nunca vira FK no DW.
2. **Crosswalk** `core.xref_identificador`: cada identificador externo vira uma linha `(tipo, valor) → docente`, com `metodo_vinculo`, `confianca`, `qtd_evidencias` e `qtd_conflitos`. O `UNIQUE (tipo, valor)` impede que um id aponte para duas pessoas.
3. **Cascata de vínculo.** Cada registro passa pelos níveis em ordem e para no primeiro que resolver:

| Nível | Método | Como | Confiança |
|---|---|---|---|
| 1 | `DIRETO` | A fonte traz `siape` | 1.00 |
| 2a | `PONTE_TURMA` | `avaliacao.id_turma` ⋈ `turmas.id_turma` → candidatos `siape`. Aceita o par cujo nome normalizado bate. O par `id_docente → siape` só é gravado se houver **0 conflitos** em todas as turmas. | 0.99 |
| 2b | `PONTE_PROJ_ENSINO` | `projetos-de-ensino` traz `siape` e `id_coordenador` na mesma linha | 0.99 |
| 3 | `NOME_UNIDADE` | Nome normalizado exato **e** mesma unidade (ou subunidade) de lotação na data da ação | 0.95 |
| 4 | `NOME_GLOBAL` | Nome exato, único no cadastro, sem `flag_homonimo` | 0.85 |
| 5 | `FUZZY` | Jaro-Winkler ≥ 0.95 dentro do bloco (unidade + chave fonética) | 0.70, vai para revisão |
| — | quarentena | Nenhum nível resolveu, há homônimo ou há conflito | não pontua |

Só vínculos com confiança ≥ 0.85 pontuam automaticamente. Os de nível 5 vão para `core.vinculo_pendente` até uma curadoria aprovar (`MANUAL`).

**Normalização de nomes:** remover acentos, caixa alta, colapsar espaços e remover pontuação. **Preservar** `JUNIOR`/`FILHO`/`NETO`/`SOBRINHO`, porque "Raimundo Silva" e "Raimundo Silva Junior" são pessoas diferentes. Partículas (`DE`, `DA`, `DOS`) só são descartadas na chave fonética de *blocking*, nunca na comparação final.

**Homônimos:** quando `nome_normalizado` se repete em `docente_mestre`, a linha recebe `flag_homonimo = TRUE`. Para essas pessoas o nível 4 fica bloqueado: só resolve com unidade (nível 3) mais uma janela temporal (admissão ≤ data da ação ≤ desligamento). Se ainda houver mais de um candidato, o registro vai para quarentena com `motivo = 'HOMONIMO'`. **Atribuir produção à pessoa errada é pior do que não atribuir.**

**Mudança de nome** (casamento, retificação): resolvida pelos níveis 1 e 2, que não dependem de nome. Por isso o nome nunca é a chave primária de nada.

### 3.3 Validação empírica (dados reais, 2025.1)

| Hipótese | Resultado |
|---|---|
| `avaliacoes.id_docente` → `siape` via `id_turma` | 2.023 `id_docente` mapeados, **0 conflitos** (relação 1:1). 7.310 de 8.763 avaliações (83%) confirmadas por nome. |
| `id_coordenador`/`id_orientador` = `pesquisadores.id_servidor` | **3.945 de 3.945** coordenadores de `projetos-de-ensino` encontrados, com nome idêntico. |
| Homônimos no cadastro `docentes` | 5 nomes repetidos em 2.865 docentes (raro, mas existe) |
| Avaliações sem vínculo (1.453) | 103 são **aposentados** (estão em `pessoas`, fora de `docentes`). 1.350 têm `siape` **ausente dos dois cadastros**; hipótese: professores substitutos/temporários. |

## 4. Achados que afetam a metodologia (para sua decisão)

1. **"Ações Integradas" não existe como dataset** no portal. `atividades-de-extensao.tipo_atividade` distingue PROGRAMA, PROJETO, CURSO, EVENTO etc. Proposta: tratar PROGRAMA como "ação integrada", com a flag `dim_acao_extensao.flag_acao_integrada`.
2. **Extensão só tem o coordenador**, identificado por nome. Não há dataset de membros, então a dimensão mede *coordenação*. Ela depende da cascata de nome; a taxa de vínculo será publicada.
3. **`autoavaliacao_aluno` avalia o aluno, não o docente.** Proposta: armazenar, mas **não usar no score**. A nota bruta usa só `postura_profissional` e `atuacao_profissional`.
4. **Taxa de resposta:** a avaliação traz `qtd_discentes` (respondentes). O total de matriculados vem de `matriculas-componentes` (contagem por `id_turma`). Com os dois, o amortecimento bayesiano fica `(n·x̄ + k·μ_depto)/(n + k)`, e prior e resultado ficam gravados em `fato_avaliacao_turma`.
5. **Presença digital não tem fonte oficial.** Recomendação: (a) SIGAA público e Lattes (data da última atualização) como base, (b) GitHub/YouTube só pelas APIs oficiais e quando o docente declarar o perfil no SIGAA/Lattes, (c) **LinkedIn fora** (os termos de uso proíbem scraping, e o vínculo por nome é frágil). Também sugiro que a dimensão meça *transparência* (Lattes atualizado, página SIGAA preenchida), não popularidade. Popularidade penaliza áreas sem cultura de redes sociais.
6. **Faixa de 1–2 estrelas:** a especificação junta as duas em "< 50". O seed propõe **2★ = 30–49,9** e **1★ < 30**. Precisa da sua aprovação.
7. **Universo do ranking:** proposta de ranquear **só** os docentes do quadro presentes em `docentes` (ativos). Aposentados e substitutos ficam no staging e não são ranqueados.
8. **Planos Individuais Docentes (PID)** vão só até 2021.2 no portal, então não servem como fonte corrente de carga horária.

## 5. Regras de exceção (como as flags são derivadas)

| Flag | Fonte | Regra (refinada na Etapa 2 com o inventário de `tipo_ausencia`) |
|---|---|---|
| `flag_afastado_capacitacao` | `ausencias`, `solicitacoes-de-afastamentos` | Afastamento para pós-graduação, pós-doc ou licença capacitação cobrindo ≥ 50% da janela do ciclo |
| `flag_cargo_gestao` | `funcoes` | Designação CD/FG/FCC vigente em algum momento da janela |
| `flag_cedido` | `ausencias` (ex.: `CESSAO EBSERH`) | Cessão vigente no fim do ciclo, o que torna o docente inelegível |
| `flag_ingresso_recente` | `docentes.admissao` | Menos de 2 anos. Ranqueia, com selo "Ingresso recente". |

Docente afastado ou em gestão **continua no ranking**: a dimensão afetada fica `NULL` e o peso é redistribuído, de modo que ele não é punido pela ausência de turmas.
