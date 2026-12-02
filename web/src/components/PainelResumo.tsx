"use client";

import { useState } from "react";
import { fmt1, fmtInt } from "@/lib/ranking";
import type { Docente, Faixa } from "@/lib/tipos";

function mediana(v: number[]): number | null {
  if (!v.length) return null;
  const s = [...v].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

const PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });

/** Hero + indicadores + distribuição de estrelas da seleção atual. */
export function PainelResumo({
  lista,
  faixas,
  estrelasAtivas,
  onAlternarEstrela,
}: {
  lista: Docente[];
  faixas: Faixa[];
  estrelasAtivas: number[];
  onAlternarEstrela: (n: number) => void;
}) {
  const elegiveis = lista.filter((d) => d.elegivel && d.score != null);
  const scores = elegiveis.map((d) => d.score as number);
  const contagem = new Map<number, number>();
  for (const d of elegiveis) if (d.estrelas) contagem.set(d.estrelas, (contagem.get(d.estrelas) ?? 0) + 1);
  const total = elegiveis.length;
  const maximo = Math.max(1, ...contagem.values());
  const altos = (contagem.get(4) ?? 0) + (contagem.get(5) ?? 0);
  const confs = elegiveis.map((d) => d.confianca).filter((c): c is number => c != null);
  const [foco, setFoco] = useState<number | null>(null);

  return (
    <section aria-label="Resumo da seleção" className="grid gap-4 rounded-xl border border-hair bg-surface p-4 md:grid-cols-[1fr_1.4fr]">
      <div className="grid min-w-0 content-start gap-4">
        <div>
          <div className="text-5xl font-semibold leading-none tracking-tight">{fmtInt(total)}</div>
          <div className="mt-1 text-sm text-ink-2">docentes ranqueados na seleção</div>
        </div>
        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          <div>
            <dt className="text-xs text-ink-2">Mediana do score</dt>
            <dd className="text-xl font-semibold">{fmt1(mediana(scores))}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-2">Com 4 ou 5 estrelas</dt>
            <dd className="text-xl font-semibold">{total ? PCT.format(altos / total) : "—"}</dd>
          </div>
          <div>
            <dt className="text-xs text-ink-2">Confiança média</dt>
            <dd className="text-xl font-semibold">{confs.length ? PCT.format(confs.reduce((a, b) => a + b, 0) / confs.length) : "—"}</dd>
          </div>
        </dl>
      </div>

      <figure className="m-0 min-w-0">
        <figcaption className="mb-2 flex items-baseline justify-between gap-2">
          <span className="text-sm font-medium">Distribuição por estrelas</span>
          <span className="hidden text-xs text-ink-2 sm:inline">clique numa faixa para filtrar</span>
        </figcaption>
        <ul className="grid gap-1.5">
          {[5, 4, 3, 2, 1].map((n) => {
            const qtd = contagem.get(n) ?? 0;
            const faixa = faixas.find((f) => f.estrelas === n);
            const ativa = estrelasAtivas.includes(n);
            const apagada = estrelasAtivas.length > 0 && !ativa;
            const descr = `${n} estrela${n > 1 ? "s" : ""} (${faixa ? `${fmt1(faixa.score_min)} a ${fmt1(Math.min(faixa.score_max, 100))}` : ""}): ${fmtInt(qtd)} docentes, ${total ? PCT.format(qtd / total) : "0%"}`;
            return (
              <li key={n}>
                <button
                  type="button"
                  aria-pressed={ativa}
                  aria-label={`${descr}. ${ativa ? "Remover filtro" : "Filtrar"}`}
                  onClick={() => onAlternarEstrela(n)}
                  onMouseEnter={() => setFoco(n)}
                  onMouseLeave={() => setFoco(null)}
                  onFocus={() => setFoco(n)}
                  onBlur={() => setFoco(null)}
                  className={`relative grid w-full grid-cols-[3.25rem_1fr_3.5rem] items-center gap-2 rounded-md px-1 py-1 text-left hover:bg-plane focus-visible:outline-2 focus-visible:outline-link ${ativa ? "bg-plane" : ""}`}
                >
                  <span className="num text-xs text-ink-2">{n} ★</span>
                  <span className="relative block h-3.5">
                    <span
                      className={`barra-dado anima-largura absolute inset-y-0 left-0 rounded-r bg-neutral-bar ${apagada ? "opacity-30" : ""}`}
                      style={{ width: `${(qtd / maximo) * 100}%`, minWidth: qtd ? 2 : 0 }}
                    />
                  </span>
                  <span className="num text-right text-xs">{fmtInt(qtd)}</span>
                  {foco === n && (
                    <span role="tooltip" className="pointer-events-none absolute right-16 top-full z-10 mt-1 whitespace-nowrap rounded-md border border-hair bg-surface px-2 py-1 text-xs shadow-lg">
                      {faixa?.rotulo} · {total ? PCT.format(qtd / total) : "0%"} da seleção
                    </span>
                  )}
                </button>
              </li>
            );
          })}
        </ul>
      </figure>
    </section>
  );
}
