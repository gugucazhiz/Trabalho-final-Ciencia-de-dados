"use client";

import { fmt1, fmtInt } from "@/lib/ranking";
import type { Docente, Faixa } from "@/lib/tipos";
import { TituloSecao } from "./Editorial";
import { Coruja } from "./Gravuras";

function mediana(v: number[]): number | null {
  if (!v.length) return null;
  const s = [...v].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

const PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });
const CONF = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** "Os números desta edição": indicadores e distribuição de estrelas da seleção atual. */
export function PainelResumo({
  lista,
  faixas,
  filtrado,
  estrelasAtivas,
  onAlternarEstrela,
}: {
  lista: Docente[];
  faixas: Faixa[];
  filtrado: boolean;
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
  const pctAltos = total ? PCT.format(altos / total) : "—";

  const numeros = [
    { valor: fmtInt(total), rotulo: "Docentes ranqueados" },
    { valor: fmt1(mediana(scores)), rotulo: "Nota mediana" },
    { valor: pctAltos, rotulo: "Com 4 ou 5 estrelas" },
    { valor: confs.length ? CONF.format(confs.reduce((a, b) => a + b, 0) / confs.length) : "—", rotulo: "Confiança média" },
  ];

  return (
    <section aria-labelledby="numeros" className="grid gap-5">
      <TituloSecao
        id="numeros"
        icone={<Coruja width={30} height={30} />}
        titulo="Os números desta edição"
        legenda={filtrado ? "Resumo da seleção atual, com os filtros aplicados." : "Resumo de todos os docentes ranqueados."}
      />

      <dl className="grid grid-cols-2 border-y border-hair sm:grid-cols-4">
        {numeros.map((n, i) => (
          <div key={n.rotulo}
            className={`flex flex-col-reverse items-center gap-1.5 px-2 py-4 text-center ${i > 0 ? "sm:border-l sm:border-dashed sm:border-hair" : ""} ${i % 2 ? "border-l border-dashed border-hair sm:border-l" : ""} ${i > 1 ? "border-t border-dashed border-hair sm:border-t-0" : ""}`}>
            <dt className="rotulo text-[11px]">{n.rotulo}</dt>
            <dd className="titulo num text-[clamp(2rem,4.5vw,2.8rem)] leading-none font-black">{n.valor}</dd>
          </div>
        ))}
      </dl>

      <div className="grid gap-6 md:grid-cols-[1.6fr_1fr]">
        <figure className="m-0 min-w-0">
          <figcaption className="mb-2 text-[15px]">
            <strong className="italic">Distribuição por estrelas</strong>
            <span className="text-sm"> — clique numa linha para filtrar</span>
          </figcaption>
          <ul>
            {[5, 4, 3, 2, 1].map((n) => {
              const qtd = contagem.get(n) ?? 0;
              const faixa = faixas.find((f) => f.estrelas === n);
              const ativa = estrelasAtivas.includes(n);
              const apagada = estrelasAtivas.length > 0 && !ativa;
              const pct = total ? PCT.format(qtd / total) : "0%";
              const rotulo = faixa?.rotulo.replace("Ativo / ", "").replace("Desenvolvimento", "desenv.") ?? "";
              return (
                <li key={n} className="border-b border-dashed border-ink-2/60">
                  <button
                    type="button"
                    aria-pressed={ativa}
                    aria-label={`${n} estrela${n > 1 ? "s" : ""}, ${faixa?.rotulo} (${faixa ? `${fmt1(faixa.score_min)} a ${fmt1(Math.min(faixa.score_max, 100))}` : ""}): ${fmtInt(qtd)} docentes, ${pct}. ${ativa ? "Remover filtro" : "Filtrar"}`}
                    onClick={() => onAlternarEstrela(n)}
                    title={`${fmtInt(qtd)} docentes`}
                    className={`grid w-full grid-cols-[8.5rem_1fr_4rem] items-center gap-3 px-1 py-2 text-left hover:bg-surface/70 ${ativa ? "bg-surface" : ""}`}
                  >
                    <span className="text-[13px] text-stamp">
                      {n} estrela{n > 1 ? "s" : ""} · <i>{rotulo}</i>
                    </span>
                    <span className="trilho relative block h-3">
                      <span
                        className={`barra-dado anima-largura absolute inset-y-0 left-0 bg-stamp hachura-vertical ${apagada ? "opacity-30" : ""}`}
                        style={{ width: `${(qtd / maximo) * 100}%`, minWidth: qtd ? 2 : 0 }}
                      />
                    </span>
                    <span className="maquina num text-right text-[13px] font-bold text-stamp">{pct}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </figure>
        <p className="capitular self-start border-l border-hair pl-4 text-[15px] leading-relaxed">
          Só {pctAltos} dos docentes {filtrado ? "desta seleção " : ""}têm quatro ou cinco estrelas. A maior parte fica entre
          uma e três, e isso é esperado: as faixas são exigentes de propósito e as notas são relativas ao próprio departamento.
        </p>
      </div>
    </section>
  );
}
