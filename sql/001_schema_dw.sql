-- =============================================================================
-- Ranking dos Docentes da UFRN — Etapa 1: Modelagem Dimensional
-- SGBD alvo: PostgreSQL 15+ (compatível com DuckDB com ajustes mínimos)
--
-- Camadas:
--   stg   -> cópia fiel dos CSVs do dados.ufrn.br (texto, sem regra de negócio)
--   core  -> resolução de identidade (crosswalk de chaves) e quarentena
--   dw    -> esquema estrela consumido pela aplicação web
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS dw;

-- =============================================================================
-- CORE — Resolução de identidade
-- =============================================================================

-- Uma linha por pessoa física docente. Chave canônica = siape.
CREATE TABLE core.docente_mestre (
    id_docente_mestre   BIGSERIAL PRIMARY KEY,
    siape               VARCHAR(10)  NOT NULL UNIQUE,
    nome                VARCHAR(200) NOT NULL,
    nome_normalizado    VARCHAR(200) NOT NULL,          -- sem acento, caixa alta, espaços colapsados
    chave_fonetica      VARCHAR(200),                   -- blocking p/ fuzzy match (ex.: metaphone-ptbr)
    flag_homonimo       BOOLEAN      NOT NULL DEFAULT FALSE, -- nome_normalizado repetido no cadastro
    origem_cadastro     VARCHAR(20)  NOT NULL           -- 'DOCENTES' | 'SERVIDORES'
        CHECK (origem_cadastro IN ('DOCENTES', 'SERVIDORES')),
    dt_carga            TIMESTAMP    NOT NULL DEFAULT now()
);
CREATE INDEX ix_docente_mestre_nome ON core.docente_mestre (nome_normalizado);

-- Crosswalk: todo identificador externo aponta para um docente mestre.
CREATE TABLE core.xref_identificador (
    id_xref             BIGSERIAL PRIMARY KEY,
    id_docente_mestre   BIGINT       NOT NULL REFERENCES core.docente_mestre,
    tipo_identificador  VARCHAR(30)  NOT NULL
        CHECK (tipo_identificador IN ('SIAPE', 'ID_SERVIDOR', 'ID_DOCENTE_SIGAA',
                                      'ID_LATTES', 'GITHUB', 'YOUTUBE', 'SITE')),
    valor               VARCHAR(100) NOT NULL,
    metodo_vinculo      VARCHAR(30)  NOT NULL
        CHECK (metodo_vinculo IN ('DIRETO',            -- a fonte já traz siape
                                  'PONTE_TURMA',       -- id_docente -> id_turma -> turmas.siape
                                  'PONTE_PROJ_ENSINO', -- projetos-de-ensino traz (siape, id_coordenador)
                                  'NOME_UNIDADE',      -- nome exato + mesma unidade
                                  'NOME_GLOBAL',       -- nome exato, único na instituição
                                  'FUZZY',             -- similaridade, exige revisão
                                  'CONFIRMADO_SIGAA',  -- produção pendente achada na página pública do docente
                                  'MANUAL')),          -- curadoria humana
    confianca           NUMERIC(4,3) NOT NULL CHECK (confianca BETWEEN 0 AND 1),
    qtd_evidencias      INTEGER      NOT NULL DEFAULT 1,   -- nº de registros que confirmaram o par
    qtd_conflitos       INTEGER      NOT NULL DEFAULT 0,   -- nº de registros que apontaram outro siape
    dataset_origem      VARCHAR(80)  NOT NULL,
    dt_vinculo          TIMESTAMP    NOT NULL DEFAULT now(),
    UNIQUE (tipo_identificador, valor)                  -- um id externo -> no máximo 1 docente
);
CREATE INDEX ix_xref_docente ON core.xref_identificador (id_docente_mestre);

-- Registros que não puderam ser vinculados com confiança suficiente.
-- Não pontuam; aparecem no relatório de qualidade de dados.
CREATE TABLE core.vinculo_pendente (
    id_pendente         BIGSERIAL PRIMARY KEY,
    dataset_origem      VARCHAR(80)  NOT NULL,
    chave_registro      VARCHAR(100) NOT NULL,           -- id_atividade, id_projeto, id_turma...
    nome_informado      VARCHAR(200),
    id_informado        VARCHAR(100),
    id_unidade_informada INTEGER,
    motivo              VARCHAR(40)  NOT NULL
        CHECK (motivo IN ('SEM_CANDIDATO', 'HOMONIMO', 'MULTIPLOS_CANDIDATOS',
                          'FUZZY_BAIXA_CONFIANCA', 'CONFLITO_PONTE', 'FORA_DO_UNIVERSO')),
    candidatos          JSONB,                           -- [{siape, score, unidade}]
    status_revisao      VARCHAR(15)  NOT NULL DEFAULT 'ABERTO'
        CHECK (status_revisao IN ('ABERTO', 'RESOLVIDO', 'DESCARTADO')),
    dt_registro         TIMESTAMP    NOT NULL DEFAULT now()
);

-- =============================================================================
-- DW — Dimensões
-- =============================================================================

-- Calendário letivo (grão: semestre).
CREATE TABLE dw.dim_periodo_letivo (
    sk_periodo          INTEGER PRIMARY KEY,             -- ex.: 20251
    ano                 SMALLINT NOT NULL,
    periodo             SMALLINT NOT NULL,               -- 1, 2 (3/4 = férias, se existirem)
    ano_periodo         CHAR(6)  NOT NULL,               -- '2025.1'
    UNIQUE (ano, periodo)
);

-- Unidade com hierarquia Departamento -> Centro achatada (SCD1).
CREATE TABLE dw.dim_unidade (
    sk_unidade          SERIAL PRIMARY KEY,
    id_unidade          INTEGER      NOT NULL UNIQUE,    -- natural key (unidades.id_unidade)
    nome_unidade        VARCHAR(200) NOT NULL,
    sigla               VARCHAR(30),
    tipo_academica      VARCHAR(60),                     -- DEPARTAMENTO, UNIDADE ACADEMICA ESPECIALIZADA...
    id_centro           INTEGER,                         -- ancestral de nível "centro"
    nome_centro         VARCHAR(200),
    sigla_centro        VARCHAR(30),
    municipio           VARCHAR(80),
    hierarquia          VARCHAR(200),                    -- '.605.446.416.' (caminho original)
    id_grupo_normalizacao INTEGER    NOT NULL,           -- unidade usada no Min-Max (própria ou centro)
    nivel_normalizacao  VARCHAR(12)  NOT NULL
        CHECK (nivel_normalizacao IN ('UNIDADE', 'CENTRO', 'INSTITUICAO'))
);

-- Docente (SCD Tipo 2: lotação, formação e situação mudam no tempo).
CREATE TABLE dw.dim_docente (
    sk_docente          SERIAL PRIMARY KEY,
    id_docente_mestre   BIGINT       NOT NULL REFERENCES core.docente_mestre,
    siape               VARCHAR(10)  NOT NULL,
    id_servidor         VARCHAR(12),
    id_docente_sigaa    VARCHAR(12),
    nome                VARCHAR(200) NOT NULL,
    nome_exibicao       VARCHAR(200) NOT NULL,           -- "Ada Cristina Scudelari"
    sexo                CHAR(1),
    formacao            VARCHAR(40),                     -- DOUTORADO, MESTRADO...
    categoria           VARCHAR(80),                     -- MAGISTÉRIO SUPERIOR | EBTT
    classe_funcional    VARCHAR(40),
    vinculo             VARCHAR(40),
    regime_trabalho     VARCHAR(40),                     -- Dedicação exclusiva, 40h, 20h
    data_admissao       DATE,
    sk_unidade_lotacao  INTEGER      NOT NULL REFERENCES dw.dim_unidade,
    url_sigaa           VARCHAR(300),                    -- portal.jsf?siape=...
    -- SCD2
    valido_de           DATE         NOT NULL,
    valido_ate          DATE         NOT NULL DEFAULT DATE '9999-12-31',
    registro_atual      BOOLEAN      NOT NULL DEFAULT TRUE,
    hash_atributos      CHAR(32)     NOT NULL            -- md5 dos atributos rastreados
);
CREATE UNIQUE INDEX ux_dim_docente_atual ON dw.dim_docente (siape) WHERE registro_atual;
CREATE INDEX ix_dim_docente_siape ON dw.dim_docente (siape, valido_de);

-- Junk dimension: combinações de situação funcional que afetam a pontuação.
CREATE TABLE dw.dim_situacao_funcional (
    sk_situacao             SMALLINT PRIMARY KEY,        -- 1 + bitmask das 5 flags
    flag_afastado_capacitacao BOOLEAN NOT NULL,          -- mestrado, doutorado, pós-doc, licença capacitação
    flag_licenca_prolongada BOOLEAN NOT NULL,            -- gestante, adotante, paternidade, saúde
    flag_cargo_gestao       BOOLEAN NOT NULL,            -- direção/chefia (CD/FG/FC) >= 180 dias; coordenação e FSR não contam
    flag_cedido             BOOLEAN NOT NULL,            -- cessão/requisição/mandato vigente: inelegível
    flag_ingresso_recente   BOOLEAN NOT NULL,            -- admissão < 2 anos: histórico curto
    flag_elegivel_ranking   BOOLEAN NOT NULL,            -- entra na ordenação pública
    descricao               VARCHAR(200) NOT NULL,
    UNIQUE (flag_afastado_capacitacao, flag_licenca_prolongada, flag_cargo_gestao,
            flag_cedido, flag_ingresso_recente)
);

-- Versão da metodologia: pesos, faixas e parâmetros ficam no banco, não no código.
CREATE TABLE dw.dim_metodologia (
    sk_metodologia      SMALLINT PRIMARY KEY,
    versao              VARCHAR(10)  NOT NULL UNIQUE,    -- '1.0.0'
    peso_ensino         NUMERIC(4,3) NOT NULL,           -- 0.350
    peso_pesquisa       NUMERIC(4,3) NOT NULL,           -- 0.300
    peso_extensao       NUMERIC(4,3) NOT NULL,           -- 0.200
    peso_digital        NUMERIC(4,3) NOT NULL,           -- 0.150
    k_prior_bayesiano   NUMERIC(6,2) NOT NULL,           -- "discentes fictícios" do prior
    taxa_resposta_referencia NUMERIC(4,3) NOT NULL,      -- inativo: o portal não publica respondentes
    min_respondentes_prior SMALLINT  NOT NULL,           -- célula menor usa prior institucional
    bonus_gestao        NUMERIC(5,2) NOT NULL,           -- v1.1.0: +5 pontos no score para direção/chefia
    min_docentes_grupo  SMALLINT     NOT NULL,           -- abaixo disso, normaliza pelo centro
    percentil_winsor_inf NUMERIC(4,3) NOT NULL,          -- ex.: 0.05
    percentil_winsor_sup NUMERIC(4,3) NOT NULL,          -- ex.: 0.95
    janela_anos         SMALLINT     NOT NULL,           -- nº de anos considerados
    publicada_em        DATE         NOT NULL,
    url_documentacao    VARCHAR(300),
    CHECK (peso_ensino + peso_pesquisa + peso_extensao + peso_digital = 1.000)
);

-- Faixas de classificação (estrelas) por versão de metodologia.
CREATE TABLE dw.dim_faixa_classificacao (
    sk_faixa            SMALLINT PRIMARY KEY,
    sk_metodologia      SMALLINT     NOT NULL REFERENCES dw.dim_metodologia,
    estrelas            SMALLINT     NOT NULL CHECK (estrelas BETWEEN 1 AND 5),
    rotulo              VARCHAR(40)  NOT NULL,           -- Excelência, Destaque...
    score_min           NUMERIC(5,2) NOT NULL,           -- inclusivo
    score_max           NUMERIC(5,2) NOT NULL,           -- exclusivo (100 é inclusivo na regra)
    UNIQUE (sk_metodologia, estrelas)
);

-- Execução do pipeline: cada publicação do ranking é um ciclo imutável.
CREATE TABLE dw.dim_ciclo_apuracao (
    sk_ciclo            INTEGER PRIMARY KEY,             -- = periodo_final (ex.: 20252)
    sk_metodologia      SMALLINT     NOT NULL REFERENCES dw.dim_metodologia,
    rotulo              VARCHAR(40)  NOT NULL,           -- 'Ranking 2025.2'
    periodo_inicial     INTEGER      NOT NULL REFERENCES dw.dim_periodo_letivo,
    periodo_final       INTEGER      NOT NULL REFERENCES dw.dim_periodo_letivo,
    dt_execucao         TIMESTAMP    NOT NULL,
    commit_pipeline     VARCHAR(40),                     -- git sha do código ETL
    hash_insumos        JSONB        NOT NULL,           -- {dataset: sha256 do CSV baixado}
    publicado           BOOLEAN      NOT NULL DEFAULT FALSE
);

-- Catálogo de indicadores: o que compõe cada dimensão do score.
CREATE TABLE dw.dim_indicador (
    sk_indicador        SMALLINT PRIMARY KEY,
    codigo              VARCHAR(40)  NOT NULL,           -- 'ENS_AVAL_AMORTECIDA' (único por versão)
    dimensao            VARCHAR(12)  NOT NULL
        CHECK (dimensao IN ('ENSINO', 'PESQUISA', 'EXTENSAO', 'DIGITAL')),
    nome                VARCHAR(120) NOT NULL,
    descricao           TEXT         NOT NULL,           -- texto exibido no modal de transparência
    peso_na_dimensao    NUMERIC(4,3) NOT NULL,           -- soma = 1 dentro da dimensão (por versão)
    sk_metodologia      SMALLINT     NOT NULL REFERENCES dw.dim_metodologia,
    dataset_fonte       VARCHAR(120) NOT NULL,           -- 'avaliacoes-de-docencia'
    transformacao       VARCHAR(20)  NOT NULL,           -- 'LINEAR' | 'LOG1P' | 'FRACAO'
    UNIQUE (codigo, sk_metodologia)
);

CREATE TABLE dw.dim_selo (
    sk_selo             SMALLINT PRIMARY KEY,
    codigo              VARCHAR(30)  NOT NULL UNIQUE,    -- 'DESTAQUE_ENSINO'
    nome                VARCHAR(80)  NOT NULL,
    criterio            TEXT         NOT NULL,           -- regra legível
    icone               VARCHAR(40)
);

CREATE TABLE dw.dim_acao_extensao (
    sk_acao             SERIAL PRIMARY KEY,
    id_atividade        BIGINT       NOT NULL UNIQUE,
    tipo_atividade      VARCHAR(30),                     -- PROGRAMA | PROJETO | CURSO | EVENTO | PRODUTO
    titulo              TEXT,
    area_tematica       VARCHAR(80),
    situacao            VARCHAR(40),
    flag_acao_integrada BOOLEAN      NOT NULL DEFAULT FALSE, -- ver doc: não há dataset próprio
    data_inicio         DATE,
    data_fim            DATE
);

CREATE TABLE dw.dim_fonte_digital (
    sk_fonte            SMALLINT PRIMARY KEY,
    codigo              VARCHAR(20)  NOT NULL UNIQUE,    -- SIGAA | LATTES | GITHUB | YOUTUBE | SITE
    metodo_coleta       VARCHAR(30)  NOT NULL,           -- PAGINA_PUBLICA | API_OFICIAL | AUTODECLARADO
    observacao          TEXT
);

-- =============================================================================
-- DW — Fatos de base (granulares, alimentam os indicadores)
-- =============================================================================

-- Os fatos de base são fotografias por ciclo (sk_ciclo na chave): reprocessar um
-- ciclo novo nunca altera o que sustentou uma nota já publicada.

-- Grão: ciclo x docente x turma (uma turma pode ter vários docentes).
CREATE TABLE dw.fato_avaliacao_turma (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,
    id_turma            BIGINT       NOT NULL,           -- dimensão degenerada
    sk_periodo          INTEGER      NOT NULL REFERENCES dw.dim_periodo_letivo,
    id_componente       INTEGER,                         -- degenerada (componentes-curriculares)
    ch_dedicada         NUMERIC(6,1),                    -- turmas.ch_dedicada_periodo
    qtd_matriculados    INTEGER,                         -- matrículas aptas a avaliar, por id_turma
    qtd_discentes_turma INTEGER,                         -- avaliacoes.qtd_discentes (tamanho da turma)
    taxa_resposta       NUMERIC(5,4),                    -- NULL: o portal não publica respondentes
    media_postura       NUMERIC(5,3),
    media_atuacao       NUMERIC(5,3),
    media_autoavaliacao NUMERIC(5,3),                    -- avalia o ALUNO: guardada, fora do score
    dp_postura          NUMERIC(5,3),
    dp_atuacao          NUMERIC(5,3),
    nota_bruta          NUMERIC(5,3),                    -- média de postura e atuação (0–10)
    n_efetivo           NUMERIC(8,3),                    -- tamanho da turma (x min(1, taxa/taxa_ref) se houver taxa)
    prior_departamento  NUMERIC(5,3),                    -- μ da população de referência no período
    nota_amortecida     NUMERIC(5,3),                    -- (n_ef·x̄ + k·μ) / (n_ef + k)
    PRIMARY KEY (sk_ciclo, sk_docente, id_turma)
);

-- Grão: ciclo x docente. O portal publica só a CONTAGEM de projetos por pesquisador
-- (dataset pesquisadores); projetos-de-pesquisa não identifica o coordenador em
-- 99,7% das linhas e termina em 2019.
CREATE TABLE dw.fato_carteira_pesquisa (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,
    qtd_projetos_coordenador INTEGER NOT NULL,
    qtd_projetos_internos    INTEGER NOT NULL,
    qtd_projetos_externos    INTEGER NOT NULL,
    qtd_grupos_coordenados   INTEGER NOT NULL,
    PRIMARY KEY (sk_ciclo, sk_docente)
);

-- Grão: ciclo x orientador x bolsista x cota.
CREATE TABLE dw.fato_orientacao_ic (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,
    id_discente         BIGINT       NOT NULL,
    id_projeto_pesquisa BIGINT,                          -- degenerada
    cota                VARCHAR(60)  NOT NULL,           -- 'PIBIC 2024-2025'
    categoria           VARCHAR(60),                     -- IC, IT, PIBIC-EM...
    tipo_bolsa          VARCHAR(30),                     -- REMUNERADA | VOLUNTÁRIO
    status              VARCHAR(30),
    PRIMARY KEY (sk_ciclo, sk_docente, id_discente, cota)
);

-- Grão: ciclo x docente x ação de extensão (o portal só identifica o coordenador).
CREATE TABLE dw.fato_participacao_extensao (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,
    sk_acao             INTEGER      NOT NULL REFERENCES dw.dim_acao_extensao,
    papel               VARCHAR(20)  NOT NULL DEFAULT 'COORDENADOR',
    ano                 SMALLINT     NOT NULL,
    qtd_discentes       INTEGER,
    publico_externo     INTEGER,
    metodo_vinculo      VARCHAR(30)  NOT NULL,           -- NOME_UNIDADE | NOME_GLOBAL | CONFIRMADO_SIGAA | MANUAL
    confianca_vinculo   NUMERIC(4,3) NOT NULL,
    PRIMARY KEY (sk_ciclo, sk_docente, sk_acao, papel)
);

-- Grão: ciclo x docente x fonte digital x coleta.
CREATE TABLE dw.fato_presenca_digital (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,
    sk_fonte            SMALLINT     NOT NULL REFERENCES dw.dim_fonte_digital,
    dt_coleta           DATE         NOT NULL,
    perfil_encontrado   BOOLEAN      NOT NULL,
    url_perfil          VARCHAR(300),
    dt_ultima_atualizacao DATE,                          -- Lattes: data de atualização
    metrica_valor       NUMERIC(12,2),                   -- campos preenchidos, meses desde atualização
    metrica_nome        VARCHAR(40),
    PRIMARY KEY (sk_ciclo, sk_docente, sk_fonte, dt_coleta)
);

-- =============================================================================
-- DW — Fatos do ranking (consumidos pela aplicação)
-- =============================================================================

-- Fato central. Grão: docente x ciclo de apuração.
CREATE TABLE dw.fato_ranking_docente (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    sk_docente          INTEGER      NOT NULL REFERENCES dw.dim_docente,      -- versão SCD2 vigente no fim do ciclo
    sk_unidade          INTEGER      NOT NULL REFERENCES dw.dim_unidade,      -- lotação no fim do ciclo
    sk_situacao         SMALLINT     NOT NULL REFERENCES dw.dim_situacao_funcional,
    sk_faixa            SMALLINT     REFERENCES dw.dim_faixa_classificacao,   -- NULL se inelegível
    -- notas normalizadas por dimensão (0–100); NULL = dimensão não aplicável (≠ zero)
    n_ensino            NUMERIC(5,2),
    n_pesquisa          NUMERIC(5,2),
    n_extensao          NUMERIC(5,2),
    n_digital           NUMERIC(5,2),
    -- pesos efetivamente aplicados (redistribuídos quando há dimensão NULL)
    peso_ef_ensino      NUMERIC(4,3) NOT NULL,
    peso_ef_pesquisa    NUMERIC(4,3) NOT NULL,
    peso_ef_extensao    NUMERIC(4,3) NOT NULL,
    peso_ef_digital     NUMERIC(4,3) NOT NULL,
    score_base          NUMERIC(5,2),                    -- Σ contribuições dos indicadores
    bonus_gestao        NUMERIC(5,2),                    -- pontos do bônus de direção/chefia (0 sem flag)
    score_final         NUMERIC(5,2),                    -- score_base + bonus_gestao (teto 100)
    estrelas            SMALLINT     CHECK (estrelas BETWEEN 1 AND 5),
    posicao_geral       INTEGER,
    posicao_unidade     INTEGER,
    percentil_geral     NUMERIC(5,2),
    -- qualidade/robustez
    semestres_disponiveis SMALLINT   NOT NULL,           -- janela menos semestres afastado/licenciado
    qtd_turmas_avaliadas INTEGER     NOT NULL DEFAULT 0,
    qtd_discentes_total INTEGER      NOT NULL DEFAULT 0,      -- discentes nas turmas avaliadas
    indice_confianca    NUMERIC(4,3),                    -- 0–1: volume de evidência por trás da nota
    CONSTRAINT pk_fato_ranking PRIMARY KEY (sk_ciclo, sk_docente),
    CHECK (score_final IS NULL OR score_final BETWEEN 0 AND 100),
    CHECK (bonus_gestao IS NULL OR bonus_gestao >= 0)
);
CREATE INDEX ix_fato_ranking_unidade ON dw.fato_ranking_docente (sk_ciclo, sk_unidade, score_final DESC);
CREATE INDEX ix_fato_ranking_score   ON dw.fato_ranking_docente (sk_ciclo, score_final DESC);

-- Decomposição auditável. Grão: docente x ciclo x indicador.
-- Alimenta o modal "Como essa nota foi calculada".
CREATE TABLE dw.fato_score_componente (
    sk_ciclo            INTEGER      NOT NULL,
    sk_docente          INTEGER      NOT NULL,
    sk_indicador        SMALLINT     NOT NULL REFERENCES dw.dim_indicador,
    valor_bruto         NUMERIC(14,4),                   -- ex.: 7 projetos coordenados
    valor_tratado       NUMERIC(14,4),                   -- após amortecimento/log/winsorização
    grupo_min           NUMERIC(14,4),                   -- min do grupo de normalização
    grupo_max           NUMERIC(14,4),                   -- max do grupo de normalização
    valor_normalizado   NUMERIC(5,2),                    -- 0–100
    contribuicao_pontos NUMERIC(5,2),                    -- pontos que somou ao score_final
    observacao          VARCHAR(200),                    -- 'amostra pequena: puxado p/ média do depto'
    PRIMARY KEY (sk_ciclo, sk_docente, sk_indicador),
    FOREIGN KEY (sk_ciclo, sk_docente) REFERENCES dw.fato_ranking_docente (sk_ciclo, sk_docente)
);

-- Estatísticas usadas na normalização (permite a qualquer pessoa refazer a conta).
-- Grão: ciclo x grupo de normalização (nível + id) x indicador.
CREATE TABLE dw.fato_estatistica_grupo (
    sk_ciclo            INTEGER      NOT NULL REFERENCES dw.dim_ciclo_apuracao,
    id_grupo_normalizacao INTEGER    NOT NULL,           -- id da unidade/centro/instituição
    nivel_normalizacao  VARCHAR(12)  NOT NULL,           -- o mesmo id pode ser UNIDADE e CENTRO
    sk_indicador        SMALLINT     NOT NULL REFERENCES dw.dim_indicador,
    qtd_docentes        INTEGER      NOT NULL,
    minimo              NUMERIC(14,4),
    maximo              NUMERIC(14,4),
    media               NUMERIC(14,4),
    p05                 NUMERIC(14,4),
    p95                 NUMERIC(14,4),
    PRIMARY KEY (sk_ciclo, id_grupo_normalizacao, nivel_normalizacao, sk_indicador)
);

-- Bridge N:N ranking <-> selos.
CREATE TABLE dw.bridge_ranking_selo (
    sk_ciclo            INTEGER      NOT NULL,
    sk_docente          INTEGER      NOT NULL,
    sk_selo             SMALLINT     NOT NULL REFERENCES dw.dim_selo,
    PRIMARY KEY (sk_ciclo, sk_docente, sk_selo),
    FOREIGN KEY (sk_ciclo, sk_docente) REFERENCES dw.fato_ranking_docente (sk_ciclo, sk_docente)
);

-- =============================================================================
-- View de consumo da aplicação: ciclo publicado mais recente
-- =============================================================================
CREATE OR REPLACE VIEW dw.vw_ranking_atual AS
SELECT
    f.posicao_geral,
    f.posicao_unidade,
    d.siape,
    d.nome_exibicao,
    d.formacao,
    u.sigla           AS departamento,
    u.sigla_centro    AS centro,
    f.n_ensino, f.n_pesquisa, f.n_extensao, f.n_digital,
    f.score_final,
    f.estrelas,
    fx.rotulo         AS classificacao,
    s.flag_afastado_capacitacao,
    s.flag_licenca_prolongada,
    s.flag_cargo_gestao,
    f.indice_confianca,
    c.rotulo          AS ciclo,
    m.versao          AS versao_metodologia
FROM dw.fato_ranking_docente f
JOIN dw.dim_docente            d  ON d.sk_docente  = f.sk_docente
JOIN dw.dim_unidade            u  ON u.sk_unidade  = f.sk_unidade
JOIN dw.dim_situacao_funcional s  ON s.sk_situacao = f.sk_situacao
JOIN dw.dim_ciclo_apuracao     c  ON c.sk_ciclo    = f.sk_ciclo
JOIN dw.dim_metodologia        m  ON m.sk_metodologia = c.sk_metodologia
LEFT JOIN dw.dim_faixa_classificacao fx ON fx.sk_faixa = f.sk_faixa
WHERE c.sk_ciclo = (SELECT max(sk_ciclo) FROM dw.dim_ciclo_apuracao WHERE publicado)
  AND s.flag_elegivel_ranking;

-- =============================================================================
-- Seed da metodologia v1.0.0 (o ETL também publica estas tabelas em CSV)
-- =============================================================================
INSERT INTO dw.dim_metodologia VALUES
  (1, '1.1.0', 0.350, 0.300, 0.200, 0.150, 10, 0.500, 30, 5.00, 5, 0.050, 0.950, 3, DATE '2026-12-01',
   'docs/02-metodologia.md');

INSERT INTO dw.dim_faixa_classificacao VALUES
  (1, 1, 5, 'Excelência',          85.00, 100.01),
  (2, 1, 4, 'Destaque',            70.00,  85.00),
  (3, 1, 3, 'Ativo / Regular',     50.00,  70.00),
  (4, 1, 2, 'Em Desenvolvimento',  30.00,  50.00),
  (5, 1, 1, 'Em Desenvolvimento',   0.00,  30.00);
