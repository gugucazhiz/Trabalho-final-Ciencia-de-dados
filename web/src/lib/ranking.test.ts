import assert from "node:assert/strict";
import { test } from "node:test";

import {
  FILTROS_PADRAO,
  filtrar,
  filtrosDaUrl,
  limiteOriginal,
  nomeUnidade,
  posicoesNaLista,
  urlDosFiltros,
} from "./ranking.ts";
import type { Docente } from "./tipos.ts";

function doc(p: Partial<Docente> & { siape: string; nome: string }): Docente {
  return {
    formacao: "DOUTORADO",
    unidade: { id: 1, nome: "DEPARTAMENTO DE FISICA", sigla: "DF" },
    centro: { id: 10, nome: "CENTRO X", sigla: "CX" },
    normalizacao: { nivel: "UNIDADE", id_grupo: 1 },
    score: 50,
    score_base: 50,
    bonus_gestao: 0,
    estrelas: 3,
    classificacao: "Ativo / Regular",
    posicao_geral: 1,
    posicao_unidade: 1,
    percentil: 50,
    notas: { ensino: 50, pesquisa: 50, extensao: 50, digital: 50 },
    pesos_efetivos: { ensino: 0.35, pesquisa: 0.3, extensao: 0.2, digital: 0.15 },
    flags: {
      flag_afastado_capacitacao: false, flag_licenca_prolongada: false, flag_cargo_gestao: false,
      flag_cedido: false, flag_ingresso_recente: false,
    },
    elegivel: true,
    selos: [],
    confianca: 1,
    resumo: { turmas: 1, turmas_avaliadas: 1, discentes_avaliadores: 10, semestres_disponiveis: 6,
      projetos_pesquisa: 0, orientacoes_ic: 0, acoes_extensao: 0 },
    url_sigaa: "",
    ...p,
  };
}

const base = [
  doc({ siape: "1", nome: "Ana Júlia", score: 80, estrelas: 4, notas: { ensino: 90, pesquisa: 10, extensao: 0, digital: 0 } }),
  doc({ siape: "2", nome: "Bruno", score: 60, notas: { ensino: null, pesquisa: 95, extensao: 0, digital: 0 } }),
  doc({ siape: "3", nome: "Carla", score: 70, elegivel: false, estrelas: null }),
  doc({ siape: "4", nome: "Diego", score: 60, centro: { id: 20, nome: "C2", sigla: "C2" }, selos: ["DESTAQUE_ENSINO"],
    flags: { flag_afastado_capacitacao: false, flag_licenca_prolongada: true, flag_cargo_gestao: true,
      flag_cedido: false, flag_ingresso_recente: false } }),
];

test("ordena por score e esconde inelegíveis sem busca", () => {
  assert.deepEqual(filtrar(base, FILTROS_PADRAO).map((d) => d.siape), ["1", "2", "4"]);
});

test("busca ignora acento e mostra inelegível depois dos elegíveis", () => {
  const r = filtrar(base, { ...FILTROS_PADRAO, busca: "ana julia" });
  assert.deepEqual(r.map((d) => d.siape), ["1"]);
  const todos = filtrar(base, { ...FILTROS_PADRAO, busca: "a" });
  assert.equal(todos.at(-1)?.siape, "3");
});

test("ordenar por dimensão manda NULL (não se aplica) para o fim", () => {
  const r = filtrar(base, { ...FILTROS_PADRAO, ordenar: "ensino" });
  assert.equal(r.at(-1)?.siape, "2");
  const p = filtrar(base, { ...FILTROS_PADRAO, ordenar: "pesquisa" });
  assert.equal(p[0].siape, "2");
});

test("filtros por centro, estrelas e etiqueta (selo ou situação)", () => {
  assert.deepEqual(filtrar(base, { ...FILTROS_PADRAO, centro: "20" }).map((d) => d.siape), ["4"]);
  assert.deepEqual(filtrar(base, { ...FILTROS_PADRAO, estrelas: [4] }).map((d) => d.siape), ["1"]);
  assert.deepEqual(filtrar(base, { ...FILTROS_PADRAO, etiqueta: "selo:DESTAQUE_ENSINO" }).map((d) => d.siape), ["4"]);
  assert.deepEqual(filtrar(base, { ...FILTROS_PADRAO, etiqueta: "sit:flag_licenca_prolongada" }).map((d) => d.siape), ["4"]);
  assert.deepEqual(filtrar(base, { ...FILTROS_PADRAO, etiqueta: "sit:flag_cargo_gestao" }).map((d) => d.siape), ["4"]);
});

test("posições na lista: empates dividem a posição", () => {
  const lista = filtrar(base, FILTROS_PADRAO);
  const pos = posicoesNaLista(lista, "score");
  assert.equal(pos.get("2"), 2);
  assert.equal(pos.get("4"), 2);
});

test("etiqueta de cedido mostra inelegíveis mesmo sem busca", () => {
  const cedido = doc({ siape: "5", nome: "Eva", elegivel: false, flags: { flag_afastado_capacitacao: false,
    flag_licenca_prolongada: false, flag_cargo_gestao: false, flag_cedido: true, flag_ingresso_recente: false } });
  assert.deepEqual(filtrar([...base, cedido], { ...FILTROS_PADRAO, etiqueta: "sit:flag_cedido" }).map((d) => d.siape), ["5"]);
});

test("link antigo com ?selo= continua funcionando", () => {
  assert.equal(filtrosDaUrl("?selo=DESTAQUE_ENSINO").filtros.etiqueta, "selo:DESTAQUE_ENSINO");
});

test("filtros vão e voltam da URL", () => {
  const f = { ...FILTROS_PADRAO, busca: "ana", centro: "10", ordenar: "pesquisa" as const, estrelas: [5, 4],
    etiqueta: "sit:flag_licenca_prolongada" };
  const url = urlDosFiltros(f, "123");
  const volta = filtrosDaUrl(url);
  assert.deepEqual(volta.filtros, { ...f, estrelas: [4, 5] });
  assert.equal(volta.aberto, "123");
  assert.equal(urlDosFiltros(FILTROS_PADRAO, null), "");
});

test("nome de unidade em caixa de título preservando siglas", () => {
  assert.equal(nomeUnidade("CERES - DEPARTAMENTO DE GEOGRAFIA"), "CERES - Departamento de Geografia");
  assert.equal(nomeUnidade("DEPARTAMENTO DE CIÊNCIAS ADMINISTRATIVAS - DEPAD"), "Departamento de Ciências Administrativas - DEPAD");
  assert.equal(nomeUnidade("ESCOLA AGRICOLA DE JUNDIAI"), "Escola Agricola de Jundiai");
  assert.equal(nomeUnidade("DEPARTAMENTO DE ARTES"), "Departamento de Artes");
});

test("limite do grupo volta da escala log", () => {
  assert.equal(limiteOriginal(Math.log1p(9), "LOG1P")?.toFixed(6), "9.000000");
  assert.equal(limiteOriginal(7, "LINEAR"), 7);
});

test("relatos: filtro de aprovação, disciplina e ordenação por taxa", () => {
  const a = doc({ siape: "1", nome: "Ana", score: 90 });
  const b = doc({ siape: "2", nome: "Bia", score: 80 });
  const c = doc({ siape: "3", nome: "Caio", score: 70 });
  const relatos = new Map([
    ["1", { aprovados: 1, reprovados: 3, total: 4, taxa_aprovacao: 25 }],
    ["2", { aprovados: 9, reprovados: 1, total: 10, taxa_aprovacao: 90 }],
  ]);
  const ctx = { relatos };
  const nomes = (l: Docente[]) => l.map((d) => d.nome);
  assert.deepEqual(nomes(filtrar([a, b, c], { ...FILTROS_PADRAO, aprovacao: "com" }, ctx)), ["Ana", "Bia"]);
  assert.deepEqual(nomes(filtrar([a, b, c], { ...FILTROS_PADRAO, aprovacao: "min:70" }, ctx)), ["Bia"]);
  assert.deepEqual(nomes(filtrar([a, b, c], { ...FILTROS_PADRAO, aprovacao: "max:50" }, ctx)), ["Ana"]);
  // sem relatos carregados, o filtro não esconde ninguém
  assert.equal(filtrar([a, b, c], { ...FILTROS_PADRAO, aprovacao: "min:70" }).length, 3);
  // ordenação pela taxa relatada: quem não tem relatos vai para o fim
  assert.deepEqual(nomes(filtrar([a, b, c], { ...FILTROS_PADRAO, ordenar: "aprovacao" }, ctx)), ["Bia", "Ana", "Caio"]);
  // disciplina
  const disc = { ...ctx, siapesDisciplina: new Set(["3"]) };
  assert.deepEqual(nomes(filtrar([a, b, c], { ...FILTROS_PADRAO, disciplina: "99" }, disc)), ["Caio"]);
});

test("relatos: filtros vão e voltam da URL", () => {
  const f = { ...FILTROS_PADRAO, aprovacao: "min:70", disciplina: "12345", ordenar: "aprovacao" as const };
  assert.deepEqual(filtrosDaUrl(urlDosFiltros(f, null)).filtros, f);
  assert.equal(filtrosDaUrl("?ap=lixo").filtros.aprovacao, "");
});
