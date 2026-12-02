"use client";

import { NOME_DIMENSAO, OPCOES_APROVACAO, SELOS_QUE_SAO_SITUACAO, SITUACOES, type Filtros, type OpcaoUnidade, type Ordenacao } from "@/lib/ranking";
import type { OpcaoDisciplina, Selo } from "@/lib/tipos";
import { FiltroDisciplina } from "./FiltroDisciplina";
import { TituloSecao } from "./Editorial";
import { Pena } from "./Gravuras";

const ORDENS: { valor: Ordenacao; rotulo: string }[] = [
  { valor: "score", rotulo: "Nota geral" },
  { valor: "ensino", rotulo: NOME_DIMENSAO.ensino },
  { valor: "pesquisa", rotulo: NOME_DIMENSAO.pesquisa },
  { valor: "extensao", rotulo: NOME_DIMENSAO.extensao },
  { valor: "digital", rotulo: NOME_DIMENSAO.digital },
  { valor: "aprovacao", rotulo: "Aprovação relatada" },
];

export type EstadoRelatos = "carregando" | "ok" | "indisponivel";

const campo = "h-10 w-full border border-hair bg-surface px-2.5 text-[15px] text-ink placeholder:text-ink-2 placeholder:italic";
const legenda = "rotulo mb-1.5 block text-[11px]";

export function BarraFiltros({
  filtros,
  centros,
  unidades,
  selos,
  disciplinaRotulo,
  estadoRelatos,
  onMudar,
  onEscolherDisciplina,
  onLimpar,
}: {
  filtros: Filtros;
  centros: OpcaoUnidade[];
  unidades: OpcaoUnidade[];
  selos: Selo[];
  disciplinaRotulo: string | null;
  estadoRelatos: EstadoRelatos;
  onMudar: (parcial: Partial<Filtros>) => void;
  onEscolherDisciplina: (op: OpcaoDisciplina | null) => void;
  onLimpar: () => void;
}) {
  const ativos =
    !!filtros.busca || !!filtros.centro || !!filtros.unidade || filtros.ordenar !== "score" ||
    filtros.estrelas.length > 0 || !!filtros.etiqueta || !!filtros.aprovacao || !!filtros.disciplina;
  const usaRelatos = !!filtros.aprovacao || filtros.ordenar === "aprovacao";
  return (
    <section aria-labelledby="procure" className="grid gap-5">
      <TituloSecao id="procure" icone={<Pena width={30} height={30} />} titulo="Procure a sua nota" />
      <form role="search" aria-labelledby="procure" onSubmit={(e) => e.preventDefault()}
        className="grid gap-4 border border-hair bg-surface/50 p-4 sm:grid-cols-2 lg:grid-cols-[1.5fr_1fr_1.2fr_1fr]">
        <label className="block">
          <span className={legenda}>Nome ou SIAPE</span>
          <input type="search" value={filtros.busca} onChange={(e) => onMudar({ busca: e.target.value })}
            placeholder="ex.: maria ou 1234567" className={campo} />
        </label>
        <label className="block">
          <span className={legenda}>Centro</span>
          <select className={campo} value={filtros.centro} onChange={(e) => onMudar({ centro: e.target.value, unidade: "" })}>
            <option value="">Todos os centros</option>
            {centros.map((c) => <option key={c.id} value={c.id}>{c.rotulo}</option>)}
          </select>
        </label>
        <label className="block">
          <span className={legenda}>Departamento</span>
          <select className={campo} value={filtros.unidade} onChange={(e) => onMudar({ unidade: e.target.value })}>
            <option value="">{filtros.centro ? "Todos os departamentos" : "Todos (escolha um centro para filtrar)"}</option>
            {unidades.map((u) => <option key={u.id} value={u.id}>{u.rotulo}</option>)}
          </select>
        </label>
        <label className="block">
          <span className={legenda}>Ordenar por</span>
          <select className={campo} value={filtros.ordenar} onChange={(e) => onMudar({ ordenar: e.target.value as Ordenacao })}>
            {ORDENS.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
          </select>
        </label>
        <div className="grid gap-4 sm:col-span-2 sm:grid-cols-2 sm:items-end lg:col-span-4 lg:grid-cols-[1fr_1.3fr_1.1fr_auto]">
          <label className="block">
            <span className={legenda}>Etiqueta</span>
            <select className={campo} value={filtros.etiqueta} onChange={(e) => onMudar({ etiqueta: e.target.value })}>
              <option value="">Todas</option>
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
          <div className="block">
            <span className={legenda} id="rotulo-disciplina">Disciplina que lecionou</span>
            <FiltroDisciplina rotuloSelecionada={disciplinaRotulo} onEscolher={onEscolherDisciplina} className={campo} />
          </div>
          <label className="block">
            <span className={legenda}>Relatos de estudantes</span>
            <select className={campo} value={filtros.aprovacao} onChange={(e) => onMudar({ aprovacao: e.target.value })}>
              {OPCOES_APROVACAO.map((o) => <option key={o.valor} value={o.valor}>{o.rotulo}</option>)}
            </select>
          </label>
          <button type="button" onClick={onLimpar} disabled={!ativos}
            className="rotulo h-10 border border-hair px-4 text-[11.5px] font-semibold hover:bg-ink hover:text-surface disabled:opacity-35 disabled:hover:bg-transparent disabled:hover:text-ink">
            Limpar filtros
          </button>
        </div>
        {usaRelatos && estadoRelatos !== "ok" && (
          <p className="maquina text-[12px] text-ink-2 sm:col-span-2 lg:col-span-4" role="status">
            {estadoRelatos === "carregando"
              ? "Buscando os relatos de estudantes na API (pode levar até um minuto se ela estiver acordando)…"
              : "Os relatos de estudantes estão indisponíveis agora; o filtro de aprovação foi ignorado."}
          </p>
        )}
      </form>
      <p className="-mt-2 text-center text-[13px] italic text-ink-2">
        Relatos de aprovação são enviados por estudantes, de forma anônima e não verificada, e <strong>não entram na nota</strong>.
      </p>
    </section>
  );
}
