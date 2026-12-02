// Lógica pura do painel (sem React): filtros, ordenação, formatação.
import type { Agregado, Dimensao, Docente, Flags } from "./tipos.ts";

export type Ordenacao = "score" | Dimensao | "aprovacao";

export type Filtros = {
  busca: string;
  centro: string; // id do centro ("" = todos)
  unidade: string; // id da unidade ("" = todas)
  ordenar: Ordenacao;
  estrelas: number[]; // vazio = todas
  etiqueta: string; // "selo:<CÓDIGO>" | "sit:<flag>" | "" (todas)
  aprovacao: string; // relatos de estudantes: "" | "com" | "min:<0-100>" | "max:<0-100>"
  disciplina: string; // id do componente curricular ("" = todas)
};

/** Dados que vêm da API (relatos não entram no score; só filtram e ordenam). */
export type ContextoRelatos = {
  relatos?: Map<string, Agregado>; // ausente enquanto a API não respondeu
  siapesDisciplina?: Set<string>; // docentes que lecionaram a disciplina filtrada
};

export const OPCOES_APROVACAO: { valor: string; rotulo: string }[] = [
  { valor: "", rotulo: "Qualquer (com ou sem relatos)" },
  { valor: "com", rotulo: "Com relatos de estudantes" },
  { valor: "min:90", rotulo: "Aprovação relatada ≥ 90%" },
  { valor: "min:70", rotulo: "Aprovação relatada ≥ 70%" },
  { valor: "min:50", rotulo: "Aprovação relatada ≥ 50%" },
  { valor: "max:50", rotulo: "Aprovação relatada < 50%" },
];

function passaAprovacao(r: Agregado | undefined, filtro: string): boolean {
  if (!filtro) return true;
  if (!r || r.total === 0 || r.taxa_aprovacao == null) return false;
  const [tipo, n] = filtro.split(":");
  if (tipo === "min") return r.taxa_aprovacao >= Number(n);
  if (tipo === "max") return r.taxa_aprovacao < Number(n);
  return true;
}

export const FILTROS_PADRAO: Filtros = {
  busca: "",
  centro: "",
  unidade: "",
  ordenar: "score",
  estrelas: [],
  etiqueta: "",
  aprovacao: "",
  disciplina: "",
};

export const NOME_DIMENSAO: Record<Dimensao, string> = {
  ensino: "Ensino",
  pesquisa: "Pesquisa",
  extensao: "Extensão",
  digital: "Transparência",
};

export const NOME_ORDENACAO: Record<Ordenacao, string> = {
  score: "Nota geral",
  ...NOME_DIMENSAO,
  aprovacao: "Aprovação relatada",
};

/** Situações funcionais usadas como etiqueta de filtro (rótulos iguais aos dos cartões). */
export const SITUACOES: { chave: keyof Flags; rotulo: string }[] = [
  { chave: "flag_cargo_gestao", rotulo: "Direção/chefia" },
  { chave: "flag_licenca_prolongada", rotulo: "Licença" },
  { chave: "flag_afastado_capacitacao", rotulo: "Afastamento p/ capacitação" },
  { chave: "flag_ingresso_recente", rotulo: "Ingresso recente" },
  { chave: "flag_cedido", rotulo: "Cedido (fora do ranking)" },
];
/** Selos que já aparecem como situação não se repetem no grupo de selos. */
export const SELOS_QUE_SAO_SITUACAO = new Set(["GESTAO", "INGRESSO_RECENTE"]);

function temEtiqueta(d: Docente, etiqueta: string): boolean {
  if (!etiqueta) return true;
  const [tipo, valor] = etiqueta.split(":");
  if (tipo === "selo") return d.selos.includes(valor);
  if (tipo === "sit") return Boolean(d.flags[valor as keyof Flags]);
  return true;
}

export const CODIGO_DIMENSAO: Record<string, Dimensao> = {
  ENSINO: "ensino",
  PESQUISA: "pesquisa",
  EXTENSAO: "extensao",
  DIGITAL: "digital",
};

export function semAcento(s: string): string {
  return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

function valorOrdenacao(d: Docente, ordem: Ordenacao, ctx: ContextoRelatos): number | null {
  if (ordem === "aprovacao") return ctx.relatos?.get(d.siape)?.taxa_aprovacao ?? null;
  return ordem === "score" ? d.score : d.notas[ordem];
}

/**
 * Filtra e ordena. Inelegíveis (cedidos) só aparecem numa busca por nome, e sempre
 * depois dos elegíveis. Na ordenação por dimensão, quem não tem a dimensão (NULL)
 * vai para o fim, porque "não se aplica" não é zero.
 */
export function filtrar(docentes: Docente[], f: Filtros, ctx: ContextoRelatos = {}): Docente[] {
  const termo = semAcento(f.busca.trim());
  const estrelas = new Set(f.estrelas);
  const saida = docentes.filter((d) => {
    // cedidos (inelegíveis) aparecem numa busca por nome ou quando a própria etiqueta é pedida
    if (!d.elegivel && !termo && f.etiqueta !== "sit:flag_cedido") return false;
    if (termo && !semAcento(d.nome).includes(termo) && !d.siape.includes(termo)) return false;
    if (f.centro && String(d.centro.id ?? "") !== f.centro) return false;
    if (f.unidade && String(d.unidade.id) !== f.unidade) return false;
    if (estrelas.size && (d.estrelas == null || !estrelas.has(d.estrelas))) return false;
    if (!temEtiqueta(d, f.etiqueta)) return false;
    // filtros de relatos só se aplicam quando os dados da API chegaram
    if (f.disciplina && ctx.siapesDisciplina && !ctx.siapesDisciplina.has(d.siape)) return false;
    if (f.aprovacao && ctx.relatos && !passaAprovacao(ctx.relatos.get(d.siape), f.aprovacao)) return false;
    return true;
  });
  return saida.sort((a, b) => {
    if (a.elegivel !== b.elegivel) return a.elegivel ? -1 : 1;
    const va = valorOrdenacao(a, f.ordenar, ctx);
    const vb = valorOrdenacao(b, f.ordenar, ctx);
    if (va == null && vb == null) return a.nome.localeCompare(b.nome, "pt-BR");
    if (va == null) return 1;
    if (vb == null) return -1;
    const desempate = f.ordenar === "aprovacao"
      ? (ctx.relatos?.get(b.siape)?.total ?? 0) - (ctx.relatos?.get(a.siape)?.total ?? 0) : 0;
    return vb - va || desempate || a.nome.localeCompare(b.nome, "pt-BR");
  });
}

/** Posição dentro da lista atual (empates dividem a posição), para ordenações por dimensão. */
export function posicoesNaLista(lista: Docente[], ordem: Ordenacao, ctx: ContextoRelatos = {}): Map<string, number> {
  const pos = new Map<string, number>();
  let anterior: number | null | undefined;
  let posicaoAtual = 0;
  lista.forEach((d, i) => {
    const v = d.elegivel ? valorOrdenacao(d, ordem, ctx) : null;
    if (v == null) return;
    if (v !== anterior) posicaoAtual = i + 1;
    anterior = v;
    pos.set(d.siape, posicaoAtual);
  });
  return pos;
}

export type OpcaoUnidade = { id: string; rotulo: string };

export function opcoesCentros(docentes: Docente[]): OpcaoUnidade[] {
  const m = new Map<string, string>();
  for (const d of docentes) {
    if (d.centro.id != null) m.set(String(d.centro.id), d.centro.sigla || nomeUnidade(d.centro.nome));
  }
  return [...m].map(([id, rotulo]) => ({ id, rotulo })).sort((a, b) => a.rotulo.localeCompare(b.rotulo, "pt-BR"));
}

export function opcoesUnidades(docentes: Docente[], centro: string): OpcaoUnidade[] {
  const m = new Map<string, string>();
  for (const d of docentes) {
    if (centro && String(d.centro.id ?? "") !== centro) continue;
    m.set(String(d.unidade.id), nomeUnidade(d.unidade.nome));
  }
  return [...m].map(([id, rotulo]) => ({ id, rotulo })).sort((a, b) => a.rotulo.localeCompare(b.rotulo, "pt-BR"));
}

const PARTICULAS = new Set(["de", "da", "do", "das", "dos", "e", "em", "para", "a", "o"]);
const SIGLAS = new Set(["UFRN", "RN", "IMD", "EAJ", "NEI", "CERES", "FACISA", "EMCM", "ECT", "HUOL", "HUAB",
  "MEJC", "EBSERH", "PPG", "STI", "SEDIS", "IMT-RN", "CCS", "CT", "CB", "CE", "CCET", "CCSA", "CCHLA"]);

/**
 * "CERES - DEPARTAMENTO DE GEOGRAFIA" -> "CERES - Departamento de Geografia".
 * Sigla preservada: colada a " - ", com "/" ou parênteses, ou na lista de siglas conhecidas.
 */
export function nomeUnidade(nome: string | null | undefined): string {
  if (!nome) return "—";
  const tokens = nome.trim().split(/\s+/);
  return tokens
    .map((p, i) => {
      const lower = p.toLocaleLowerCase("pt-BR");
      // prefixo "CERES - ..." ou sufixo "... - DEPAD"
      const junto = (i === 0 && tokens[1] === "-") || (i === tokens.length - 1 && tokens[i - 1] === "-");
      const ehSigla = !/[a-zà-ý]/.test(p) && (SIGLAS.has(p) || p.includes("/") || /^\(.*\)$/.test(p) || junto);
      if (p === "-" || ehSigla) return p;
      if (i > 0 && PARTICULAS.has(lower)) return lower;
      return lower.charAt(0).toLocaleUpperCase("pt-BR") + lower.slice(1);
    })
    .join(" ");
}

const NUM = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1, minimumFractionDigits: 1 });
const INT = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });

export function fmt1(v: number | null | undefined): string {
  return v == null ? "—" : NUM.format(v);
}

export function fmtInt(v: number | null | undefined): string {
  return v == null ? "—" : INT.format(v);
}

/** Lê/escreve filtros na query string (?q=&centro=&unidade=&ordem=&estrelas=4,5&etiqueta=&d=siape). */
export function filtrosDaUrl(search: string): { filtros: Filtros; aberto: string | null } {
  const p = new URLSearchParams(search);
  const ordem = p.get("ordem");
  const validas: Ordenacao[] = ["score", "ensino", "pesquisa", "extensao", "digital", "aprovacao"];
  return {
    filtros: {
      busca: p.get("q") ?? "",
      centro: p.get("centro") ?? "",
      unidade: p.get("unidade") ?? "",
      ordenar: validas.includes(ordem as Ordenacao) ? (ordem as Ordenacao) : "score",
      estrelas: (p.get("estrelas") ?? "")
        .split(",")
        .map(Number)
        .filter((n) => n >= 1 && n <= 5),
      etiqueta: p.get("etiqueta") ?? (p.get("selo") ? `selo:${p.get("selo")}` : ""),
      aprovacao: OPCOES_APROVACAO.some((o) => o.valor === p.get("ap")) ? (p.get("ap") as string) : "",
      disciplina: p.get("disc") ?? "",
    },
    aberto: p.get("d"),
  };
}

export function urlDosFiltros(f: Filtros, aberto: string | null): string {
  const p = new URLSearchParams();
  if (f.busca) p.set("q", f.busca);
  if (f.centro) p.set("centro", f.centro);
  if (f.unidade) p.set("unidade", f.unidade);
  if (f.ordenar !== "score") p.set("ordem", f.ordenar);
  if (f.estrelas.length) p.set("estrelas", [...f.estrelas].sort().join(","));
  if (f.etiqueta) p.set("etiqueta", f.etiqueta);
  if (f.aprovacao) p.set("ap", f.aprovacao);
  if (f.disciplina) p.set("disc", f.disciplina);
  if (aberto) p.set("d", aberto);
  const s = p.toString();
  return s ? `?${s}` : "";
}

/** Converte o limite do grupo (que pode estar em escala log) de volta à unidade original. */
export function limiteOriginal(v: number | null, transformacao: string): number | null {
  if (v == null) return null;
  return transformacao === "LOG1P" ? Math.expm1(v) : v;
}
