"use client";

import { NOME_DIMENSAO, SELOS_QUE_SAO_SITUACAO, SITUACOES, type Filtros, type OpcaoUnidade, type Ordenacao } from "@/lib/ranking";
import type { Selo } from "@/lib/tipos";
import { IconeLupa, IconeX } from "./Icones";

const ORDENS: { valor: Ordenacao; rotulo: string }[] = [
  { valor: "score", rotulo: "Score geral" },
  { valor: "ensino", rotulo: NOME_DIMENSAO.ensino },
  { valor: "pesquisa", rotulo: NOME_DIMENSAO.pesquisa },
  { valor: "extensao", rotulo: NOME_DIMENSAO.extensao },
  { valor: "digital", rotulo: NOME_DIMENSAO.digital },
];

const campo =
  "h-9 w-full rounded-md border border-hair bg-surface px-2 text-sm text-ink focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-link";

export function BarraFiltros({
  filtros,
  centros,
  unidades,
  selos,
  onMudar,
  onLimpar,
}: {
  filtros: Filtros;
  centros: OpcaoUnidade[];
  unidades: OpcaoUnidade[];
  selos: Selo[];
  onMudar: (parcial: Partial<Filtros>) => void;
  onLimpar: () => void;
}) {
  const ativos =
    !!filtros.busca || !!filtros.centro || !!filtros.unidade || filtros.ordenar !== "score" ||
    filtros.estrelas.length > 0 || !!filtros.etiqueta;
  return (
    <form role="search" onSubmit={(e) => e.preventDefault()}
      className="grid gap-3 rounded-xl border border-hair bg-surface p-3 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1.3fr_1.25fr_1fr_auto]">
      <label className="relative block">
        <span className="sr-only">Buscar docente por nome ou SIAPE</span>
        <IconeLupa className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-2" />
        <input
          type="search"
          value={filtros.busca}
          onChange={(e) => onMudar({ busca: e.target.value })}
          placeholder="Buscar docente ou SIAPE"
          className={`${campo} pl-8`}
        />
      </label>
      <label className="block">
        <span className="sr-only">Centro</span>
        <select className={campo} value={filtros.centro} onChange={(e) => onMudar({ centro: e.target.value, unidade: "" })}>
          <option value="">Todos os centros</option>
          {centros.map((c) => <option key={c.id} value={c.id}>{c.rotulo}</option>)}
        </select>
      </label>
      <label className="block">
        <span className="sr-only">Departamento</span>
        <select className={campo} value={filtros.unidade} onChange={(e) => onMudar({ unidade: e.target.value })}>
          <option value="">Todos os departamentos</option>
          {unidades.map((u) => <option key={u.id} value={u.id}>{u.rotulo}</option>)}
        </select>
      </label>
      <label className="block">
        <span className="sr-only">Ordenar por</span>
        <select className={campo} value={filtros.ordenar} onChange={(e) => onMudar({ ordenar: e.target.value as Ordenacao })}>
          {ORDENS.map((o) => <option key={o.valor} value={o.valor}>Ordem: {o.rotulo}</option>)}
        </select>
      </label>
      <label className="block">
        <span className="sr-only">Etiqueta (selo ou situação)</span>
        <select className={campo} value={filtros.etiqueta} onChange={(e) => onMudar({ etiqueta: e.target.value })}>
          <option value="">Todas as etiquetas</option>
          <optgroup label="Situação">
            {SITUACOES.map((s) => <option key={s.chave} value={`sit:${s.chave}`}>{s.rotulo}</option>)}
          </optgroup>
          <optgroup label="Selos">
            {selos.filter((s) => !SELOS_QUE_SAO_SITUACAO.has(s.codigo)).map((s) => (
              <option key={s.codigo} value={`selo:${s.codigo}`}>{s.nome}</option>
            ))}
          </optgroup>
        </select>
      </label>
      <button type="button" onClick={onLimpar} disabled={!ativos}
        className="inline-flex h-9 items-center justify-center gap-1 rounded-md px-3 text-sm text-ink-2 hover:bg-plane disabled:opacity-40">
        <IconeX width={14} height={14} /> Limpar
      </button>
    </form>
  );
}
