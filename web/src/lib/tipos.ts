// Contrato com o ETL (etl/ranking_etl/saida.py::json_publico).

export const DIMENSOES = ["ensino", "pesquisa", "extensao", "digital"] as const;
export type Dimensao = (typeof DIMENSOES)[number];

export type Flags = {
  flag_afastado_capacitacao: boolean;
  flag_licenca_prolongada: boolean;
  flag_cargo_gestao: boolean;
  flag_cedido: boolean;
  flag_ingresso_recente: boolean;
};

export type Docente = {
  siape: string;
  nome: string;
  formacao: string | null;
  unidade: { id: number; nome: string | null; sigla: string | null };
  centro: { id: number | null; nome: string | null; sigla: string | null };
  normalizacao: { nivel: "UNIDADE" | "CENTRO" | "INSTITUICAO"; id_grupo: number };
  score: number | null; // score_base + bonus_gestao
  score_base: number | null; // soma das contribuições dos indicadores
  bonus_gestao: number | null; // pontos do bônus de direção/chefia
  estrelas: number | null;
  classificacao: string | null;
  posicao_geral: number | null;
  posicao_unidade: number | null;
  percentil: number | null;
  notas: Record<Dimensao, number | null>;
  pesos_efetivos: Record<Dimensao, number>;
  flags: Flags;
  elegivel: boolean;
  selos: string[];
  confianca: number | null;
  resumo: {
    turmas: number;
    turmas_avaliadas: number;
    discentes_avaliadores: number;
    semestres_disponiveis: number;
    projetos_pesquisa: number;
    orientacoes_ic: number;
    acoes_extensao: number;
  };
  url_sigaa: string;
};

export type Componente = {
  codigo: string;
  dimensao: "ENSINO" | "PESQUISA" | "EXTENSAO" | "DIGITAL";
  valor_bruto: number | null;
  valor_tratado: number | null;
  grupo_min: number | null;
  grupo_max: number | null;
  normalizado: number | null;
  peso_na_dimensao: number;
  pontos: number | null;
  observacao: string | null;
};

export type DocenteDetalhe = Docente & { componentes: Componente[] };

export type Indicador = {
  sk_indicador: number;
  codigo: string;
  dimensao: "ENSINO" | "PESQUISA" | "EXTENSAO" | "DIGITAL";
  nome: string;
  descricao: string;
  peso_na_dimensao: number;
  dataset_fonte: string;
  transformacao: "LINEAR" | "LOG1P" | "FRACAO";
};

export type Selo = { sk_selo: number; codigo: string; nome: string; criterio: string; icone: string };
export type Faixa = { estrelas: number; rotulo: string; score_min: number; score_max: number };

export type Metadados = {
  ciclo: string;
  sk_ciclo: number;
  periodos: string[];
  janela: { inicio: string; fim: string };
  gerado_em: string;
  fonte: "real" | "simulada";
  metodologia: {
    versao: string;
    pesos: Record<"ENSINO" | "PESQUISA" | "EXTENSAO" | "DIGITAL", number>;
    k_prior: number;
    bonus_gestao: number;
    min_docentes_grupo: number;
    winsor: [number, number];
  };
  faixas: Faixa[];
  indicadores: Indicador[];
  selos: Selo[];
  qualidade: Record<string, unknown>;
};

export type Resumo = { metadados: Metadados; docentes: Docente[] };

// ---------- relatos de aprovação (API; não entram no score) ----------
export type Resultado = "APROVADO" | "REPROVADO";
export type Agregado = { aprovados: number; reprovados: number; total: number; taxa_aprovacao: number | null };
export type Disciplina = {
  id: string;
  codigo: string | null;
  nome: string;
  nivel: string | null;
  periodos: string[];
  turmas: number;
  relatos: Agregado;
  meu_relato: Resultado | null;
};
export type DisciplinasDoDocente = { siape: string; relatos_disponiveis: boolean; geral: Agregado; disciplinas: Disciplina[] };
export type OpcaoDisciplina = { id: string; codigo: string | null; nome: string; docentes: number };
