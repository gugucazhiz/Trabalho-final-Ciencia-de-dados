"use client";

import { Fragment, useEffect, useRef, useState } from "react";
import { CODIGO_DIMENSAO, fmt1, fmtInt, limiteOriginal, NOME_DIMENSAO, nomeUnidade } from "@/lib/ranking";
import { DIMENSOES, type Componente, type Dimensao, type DocenteDetalhe, type Indicador, type Metadados, type Selo } from "@/lib/tipos";
import { Amostra, CLASSE_COR, HACHURA } from "./BarrasDimensao";
import { numeroEdicao, ordinal } from "./Editorial";
import { Estrelas } from "./Estrelas";
import { IconeSaida, IconeX } from "./Icones";
import { RelatosDocente } from "./RelatosDocente";
import { explicacaoFlags, ListaFlags, ListaSelos } from "./Selos";

const DEC2 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
const DEC3 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });
const PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

/** Formata um valor do indicador na unidade em que ele faz sentido para quem lê. */
function valorLegivel(codigo: string, v: number | null, curto = false): string {
  if (v == null || Number.isNaN(v)) return "—";
  switch (codigo) {
    case "ENS_AVAL": return curto ? DEC2.format(v) : `${DEC2.format(v)} / 10`;
    case "ENS_CARGA": return curto ? fmtInt(v) : `${fmtInt(v)} h/sem.`;
    case "PESQ_PROJETOS": return curto ? fmtInt(v) : `${fmtInt(v)} projeto${Math.round(v) === 1 ? "" : "s"}`;
    case "PESQ_IC": return curto ? fmtInt(v) : `${fmtInt(v)} orientaç${Math.round(v) === 1 ? "ão" : "ões"}`;
    case "PESQ_GRUPO": return v >= 1 ? "Sim" : "Não";
    case "EXT_ACOES": return curto ? fmtInt(v) : `${fmtInt(v)} pts de ação`;
    case "EXT_DISCENTES": return curto ? fmtInt(v) : `${fmtInt(v)} discentes`;
    case "DIG_PERFIL": return curto ? fmtInt(v * 5) : `${fmtInt(v * 5)} de 5 campos`;
    case "DIG_LATTES": return PCT.format(v);
    case "DIG_CANAIS": return v >= 1 ? "Sim" : "Não";
    default: return DEC3.format(v);
  }
}

const NIVEL: Record<string, string> = {
  UNIDADE: "o próprio departamento",
  CENTRO: "o centro inteiro (o departamento tem menos de 5 docentes)",
  INSTITUICAO: "toda a UFRN (unidade sem centro identificado ou muito pequena)",
};

const ROMANO = ["I", "II", "III", "IV"];

export function ModalCalculo({
  siape,
  metadados,
  catalogoSelos,
  onFechar,
  onRelatoAlterado,
}: {
  siape: string;
  metadados: Metadados;
  catalogoSelos: Map<string, Selo>;
  onFechar: () => void;
  onRelatoAlterado: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [estado, setEstado] = useState<{ siape: string; doc?: DocenteDetalhe; erro?: string } | null>(null);
  const doc = estado?.siape === siape ? estado.doc : undefined;
  const erro = estado?.siape === siape ? estado.erro : undefined;

  useEffect(() => {
    const dlg = ref.current;
    if (dlg && !dlg.open) dlg.showModal();
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    fetch(`/data/docentes/${siape}.json`, { signal: ctrl.signal })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<DocenteDetalhe>;
      })
      .then((d) => setEstado({ siape, doc: d }))
      .catch((e: unknown) => {
        if (!ctrl.signal.aborted) setEstado({ siape, erro: e instanceof Error ? e.message : String(e) });
      });
    return () => ctrl.abort();
  }, [siape]);

  const indicadores = new Map(metadados.indicadores.map((i) => [i.codigo, i]));

  return (
    <dialog
      ref={ref}
      onClose={onFechar}
      onClick={(e) => { if (e.target === ref.current) ref.current?.close(); }}
      aria-labelledby="titulo-calculo"
      className="m-auto max-h-[94vh] w-[min(60rem,calc(100vw-1rem))] overflow-hidden border-0 bg-transparent p-0 text-ink backdrop:bg-[#1d1a16]/55"
    >
      <div className={`${doc?.estrelas === 5 ? "moldura-destaque" : "moldura"} m-1.5 max-h-[calc(94vh-0.75rem)] overflow-y-auto bg-surface`}>
        <div className="sticky top-0 z-10 flex items-start justify-between gap-4 bg-surface px-5 pt-5 pb-3 sm:px-8">
          <div className="min-w-0">
            <p className="maquina text-[12px] tracking-wider uppercase">
              Como essa nota foi calculada{doc?.posicao_geral ? ` · Nº ${numeroEdicao(doc.posicao_geral)}` : ""}
            </p>
            <h2 id="titulo-calculo" className="titulo mt-1 text-[clamp(1.5rem,4vw,2.3rem)] leading-tight font-black">
              {doc?.nome ?? "Carregando…"}
            </h2>
            {doc && (
              <p className="text-[15px] italic text-ink-2">
                {nomeUnidade(doc.unidade.nome)}{doc.centro.sigla ? ` · ${doc.centro.sigla}` : ""}
              </p>
            )}
          </div>
          <button type="button" autoFocus onClick={() => ref.current?.close()}
            className="grid h-11 w-11 shrink-0 place-items-center border border-hair hover:bg-ink hover:text-surface" aria-label="Fechar">
            <IconeX width={20} height={20} />
          </button>
        </div>
        <div className="mx-5 border-t-[3px] border-double border-hair sm:mx-8" />

        {erro && <p className="px-8 py-6 text-sm">Não foi possível carregar o detalhe ({erro}).</p>}
        {!doc && !erro && (
          <div className="grid gap-3 px-8 py-6" aria-busy="true">
            {[1, 2, 3].map((i) => <div key={i} className="h-16 animate-pulse bg-surface-2" />)}
          </div>
        )}
        {doc && <Conteudo doc={doc} metadados={metadados} indicadores={indicadores} catalogoSelos={catalogoSelos} />}
        {doc && (
          <section aria-labelledby="h-relatos" className="mx-5 mb-8 grid gap-3 border-t-2 border-hair pt-8 sm:mx-8">
            <TituloParte n={4} id="h-relatos">Relatos de estudantes</TituloParte>
            <p className="text-[15px] leading-relaxed text-ink-2">
              Aprovação e reprovação contadas por quem cursou disciplinas com este docente. Ficam à parte: <strong>não
              mudam a nota acima</strong>, só ajudam quem está escolhendo turma.
            </p>
            <RelatosDocente siape={doc.siape} onAlterado={onRelatoAlterado} />
          </section>
        )}
      </div>
    </dialog>
  );
}

function TituloParte({ n, id, children }: { n: number; id: string; children: React.ReactNode }) {
  return (
    <h3 id={id} className="titulo text-[clamp(1.2rem,2.6vw,1.6rem)] leading-tight font-black uppercase">
      <span className="text-stamp">{ROMANO[n - 1]}.</span> {children}
    </h3>
  );
}

/** Régua do grupo (p5 → p95) com o losango vermelho onde o valor do docente cai. */
function Regua({ c, transformacao }: { c: Componente; transformacao: string }) {
  if (c.grupo_min == null || c.grupo_max == null) return <span className="text-ink-2">—</span>;
  const lo = c.grupo_min, hi = c.grupo_max;
  const v = c.valor_tratado;
  const pos = v == null ? null : hi > lo ? Math.min(1, Math.max(0, (v - lo) / (hi - lo))) : v > lo ? 1 : 0;
  const rLo = valorLegivel(c.codigo, limiteOriginal(lo, transformacao), true);
  const rHi = valorLegivel(c.codigo, limiteOriginal(hi, transformacao), true);
  return (
    <span className="maquina grid grid-cols-[auto_1fr_auto] items-center gap-1.5 text-[11px] text-ink-2"
      aria-label={`Faixa do grupo de ${rLo} a ${rHi}`}>
      <span className="num">{rLo}</span>
      <span className="relative block h-3" aria-hidden>
        <span className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-ink" />
        <span className="absolute top-0 left-0 h-3 w-px bg-ink" />
        <span className="absolute top-0 right-0 h-3 w-px bg-ink" />
        {pos != null && (
          <span className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rotate-45 bg-stamp" style={{ left: `${pos * 100}%` }} />
        )}
      </span>
      <span className="num">{rHi}</span>
    </span>
  );
}

function Conteudo({ doc, metadados, indicadores, catalogoSelos }: {
  doc: DocenteDetalhe; metadados: Metadados; indicadores: Map<string, Indicador>; catalogoSelos: Map<string, Selo>;
}) {
  const pontos = Object.fromEntries(DIMENSOES.map((d) => {
    const n = doc.notas[d];
    return [d, n == null ? null : n * doc.pesos_efetivos[d]];
  })) as Record<Dimensao, number | null>;
  const porDim = new Map<Dimensao, Componente[]>();
  for (const c of doc.componentes) {
    const d = CODIGO_DIMENSAO[c.dimensao];
    porDim.set(d, [...(porDim.get(d) ?? []), c]);
  }
  const flags = explicacaoFlags(doc.flags);
  const bonus = doc.bonus_gestao ?? 0;
  const th = "rotulo px-3 py-2 text-[11px] font-semibold";

  return (
    <div className="grid gap-10 px-5 pt-5 pb-8 sm:px-8">
      {/* ---------- placar ---------- */}
      <section className="flex flex-wrap items-end gap-x-8 gap-y-3">
        <p className="flex items-baseline gap-2">
          <span className="titulo num text-[clamp(3.4rem,9vw,5rem)] leading-[0.85] font-black">{fmt1(doc.score)}</span>
          <span className="maquina text-[13px]">de 100 pontos</span>
        </p>
        <div className="grid gap-1.5">
          {doc.estrelas != null ? (
            <>
              <Estrelas n={doc.estrelas} tamanho={26} />
              <p className="rotulo text-[13px] font-semibold">
                {doc.estrelas}★ {doc.classificacao}
                {doc.posicao_unidade != null && <> · {ordinal(doc.posicao_unidade)} no departamento</>}
              </p>
            </>
          ) : (
            <p className="carimbo rotulo w-fit px-2 py-0.5 text-[12px] font-semibold">Fora da ordenação · cedido</p>
          )}
        </div>
        <div className="grid gap-1.5">
          <ListaSelos codigos={doc.selos} catalogo={catalogoSelos} gestao={doc.flags.flag_cargo_gestao} />
          <ListaFlags flags={doc.flags} />
        </div>
        <p className="maquina w-full text-[12px] text-ink-2">
          {doc.posicao_geral ? <>{ordinal(doc.posicao_geral)} posição geral · percentil {fmt1(doc.percentil)} · </> : null}
          confiança da nota {doc.confianca != null ? PCT.format(doc.confianca) : "—"} (quanta evidência sustenta o número)
        </p>
      </section>

      {/* ---------- I. composição ---------- */}
      <section aria-labelledby="h-composicao" className="grid gap-3">
        <TituloParte n={1} id="h-composicao">Composição da nota</TituloParte>
        <p className="text-[15px] leading-relaxed text-ink-2">
          Cada dimensão contribui com pontos proporcionais ao seu peso. Dimensão que não se aplica sai da conta e seu peso é
          redistribuído.
        </p>

        <div>
          <div className="trilho flex h-8 w-full" role="img"
            aria-label={[...DIMENSOES.map((d) => `${NOME_DIMENSAO[d]}: ${pontos[d] == null ? "não se aplica" : `${fmt1(pontos[d])} pontos`}`),
              ...(bonus > 0 ? [`Bônus de direção/chefia: ${fmt1(bonus)} pontos`] : [])].join("; ")}>
            {DIMENSOES.filter((d) => (pontos[d] ?? 0) > 0).map((d) => (
              <div key={d} className={`barra-dado h-full border-r border-hair ${CLASSE_COR[d]} ${HACHURA[d]}`}
                style={{ width: `${pontos[d]}%` }} title={`${NOME_DIMENSAO[d]}: ${fmt1(pontos[d])} pontos`} />
            ))}
            {bonus > 0 && (
              <div className="barra-dado h-full bg-ink" style={{ width: `${bonus}%` }} title={`Bônus de direção/chefia: ${fmt1(bonus)} pontos`} />
            )}
          </div>
          <div className="maquina mt-1 flex justify-between text-[11px] text-ink-2" aria-hidden><span>0</span><span>50</span><span>100</span></div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[30rem] text-[15px]">
            <caption className="sr-only">Nota por dimensão, peso efetivo e pontos</caption>
            <thead>
              <tr className="border-b-2 border-hair text-left">
                <th className={th}>Dimensão</th>
                <th className={`${th} text-center`}>Nota</th>
                <th className={`${th} text-right`}>Peso efetivo</th>
                <th className={`${th} text-right`}>Pontos</th>
              </tr>
            </thead>
            <tbody className="maquina num">
              {DIMENSOES.map((d) => (
                <tr key={d} className="border-b border-dotted border-ink-2">
                  <td className="px-3 py-2.5"><span className="rotulo inline-flex items-center gap-2.5 text-[13px]"><Amostra d={d} className="h-4 w-4" />{NOME_DIMENSAO[d]}</span></td>
                  <td className="px-3 py-2.5 text-center font-bold">{doc.notas[d] == null ? "n/a" : fmt1(doc.notas[d])}</td>
                  <td className="px-3 py-2.5 text-right">{doc.notas[d] == null ? "0% (redistribuído)" : `${fmt1(doc.pesos_efetivos[d] * 100)}%`}</td>
                  <td className="px-3 py-2.5 text-right font-bold">{pontos[d] == null ? "—" : fmt1(pontos[d])}</td>
                </tr>
              ))}
              <tr className="border-b border-dotted border-ink-2">
                <td className="rotulo px-3 py-2.5 text-[13px]" colSpan={3}>Nota base</td>
                <td className="px-3 py-2.5 text-right font-bold">{fmt1(doc.score_base)}</td>
              </tr>
              {bonus > 0 && (
                <tr className="border-b border-dotted border-ink-2">
                  <td className="rotulo px-3 py-2.5 text-[13px]" colSpan={3}>
                    Bônus de direção/chefia <span className="normal-case tracking-normal text-ink-2">(+{fmtInt(metadados.metodologia.bonus_gestao)}, teto 100)</span>
                  </td>
                  <td className="px-3 py-2.5 text-right font-bold">+{fmt1(bonus)}</td>
                </tr>
              )}
              <tr className={`border-t-[3px] border-double border-hair`}>
                <td className="titulo px-3 py-3 text-lg font-black uppercase" colSpan={3}>Nota final</td>
                <td className="titulo px-3 py-3 text-right text-xl font-black">{fmt1(doc.score)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* ---------- II. indicadores ---------- */}
      <section aria-labelledby="h-ind" className="grid gap-3">
        <TituloParte n={2} id="h-ind">Indicadores, um a um</TituloParte>
        <p className="text-[15px] leading-relaxed text-ink-2">
          Valor bruto, onde ele cai na faixa do grupo (do percentil 5 ao 95, comparando com {NIVEL[doc.normalizacao.nivel]}),
          a nota normalizada e os pontos que entregou na dimensão.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[42rem] text-[15px]">
            <caption className="sr-only">Indicadores de cada dimensão</caption>
            <thead>
              <tr className="border-b-2 border-hair text-left">
                <th className={th}>Indicador</th>
                <th className={`${th} text-right`}>Valor bruto</th>
                <th className={`${th} w-[30%]`}>Faixa do grupo · p5 → p95</th>
                <th className={`${th} text-right`}>Nota</th>
                <th className={`${th} text-right`}>Pontos</th>
              </tr>
            </thead>
            <tbody>
              {DIMENSOES.map((d) => {
                const comps = porDim.get(d) ?? [];
                const naoSeAplica = doc.notas[d] == null;
                return (
                  <Fragment key={d}>
                    <tr className="border-y border-hair bg-surface-2">
                      <th scope="rowgroup" colSpan={5} className="rotulo px-3 py-1.5 text-left text-[12px] font-semibold">
                        <span className="inline-flex items-center gap-2"><Amostra d={d} />{NOME_DIMENSAO[d]}</span>
                        {!naoSeAplica && <span className="ml-3 font-normal normal-case tracking-normal text-ink-2">nota {fmt1(doc.notas[d])}</span>}
                      </th>
                    </tr>
                    {naoSeAplica ? (
                      <tr className="border-b border-dotted border-ink-2">
                        <td colSpan={5} className="px-3 py-2.5 text-sm italic text-ink-2">
                          n/a — {comps.find((c) => c.observacao)?.observacao ?? "sem dado aplicável no período."} A dimensão não se aplica,
                          não vale zero, e seu peso foi redistribuído.
                        </td>
                      </tr>
                    ) : comps.map((c) => {
                      const ind = indicadores.get(c.codigo);
                      return (
                        <tr key={c.codigo} className="border-b border-dotted border-ink-2 align-middle">
                          <td className="px-3 py-2">
                            <span title={ind?.descricao}>{ind?.nome ?? c.codigo}</span>
                            <span className="maquina ml-1.5 text-[11px] text-ink-2">peso {PCT.format(c.peso_na_dimensao)}</span>
                            {c.observacao && <p className="mt-0.5 text-xs italic text-ink-2">{c.observacao}</p>}
                          </td>
                          <td className="maquina num px-3 py-2 text-right font-bold whitespace-nowrap">{valorLegivel(c.codigo, c.valor_bruto)}</td>
                          <td className="px-3 py-2"><Regua c={c} transformacao={ind?.transformacao ?? "LINEAR"} /></td>
                          <td className="maquina num px-3 py-2 text-right">{c.normalizado == null ? <i className="text-ink-2">n/a</i> : fmt1(c.normalizado)}</td>
                          <td className="maquina num px-3 py-2 text-right font-bold">{c.pontos == null ? "—" : fmt1(c.pontos)}</td>
                        </tr>
                      );
                    })}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
        <p className="text-sm italic text-ink-2">
          Contagens usam log(1 + x): passar de 0 para 3 pesa mais do que de 20 para 23. A avaliação discente de cada turma é
          puxada para a média do departamento quanto menor a turma (k = {fmtInt(metadados.metodologia.k_prior)}).
        </p>
      </section>

      {/* ---------- III. contexto ---------- */}
      <section aria-labelledby="h-ctx" className="grid gap-3">
        <TituloParte n={3} id="h-ctx">Contexto considerado</TituloParte>
        <ul className="grid gap-1.5 text-[15px]">
          <li>— Janela: {metadados.periodos[0]} a {metadados.periodos.at(-1)} ({doc.resumo.semestres_disponiveis} de {metadados.periodos.length} semestres disponíveis para ensino).</li>
          <li>— Turmas: {fmtInt(doc.resumo.turmas)} ({fmtInt(doc.resumo.turmas_avaliadas)} com avaliação, {fmtInt(doc.resumo.discentes_avaliadores)} discentes nessas turmas).</li>
          {flags.map((f) => <li key={f}>— {f}</li>)}
        </ul>
        <div className="flex flex-wrap gap-5 pt-1 text-[15px]">
          <a href={doc.url_sigaa} target="_blank" rel="noreferrer" className="sublinhado inline-flex items-center gap-1">
            Perfil público no SIGAA <IconeSaida width={13} height={13} />
          </a>
          <a href="/metodologia/" className="sublinhado">Metodologia completa</a>
        </div>
      </section>
    </div>
  );
}
