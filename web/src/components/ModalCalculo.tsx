"use client";

import { useEffect, useRef, useState } from "react";
import { CODIGO_DIMENSAO, fmt1, fmtInt, limiteOriginal, NOME_DIMENSAO, nomeUnidade } from "@/lib/ranking";
import { DIMENSOES, type Componente, type Dimensao, type DocenteDetalhe, type Indicador, type Metadados, type Selo } from "@/lib/tipos";
import { CLASSE_COR } from "./BarrasDimensao";
import { Estrelas } from "./Estrelas";
import { IconeSaida, IconeX } from "./Icones";
import { explicacaoFlags, ListaSelos } from "./Selos";

const DEC2 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
const DEC3 = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 3 });
const PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

/** Formata um valor do indicador na unidade em que ele faz sentido para quem lê. */
function valorLegivel(codigo: string, v: number | null): string {
  if (v == null || Number.isNaN(v)) return "—";
  switch (codigo) {
    case "ENS_AVAL": return `${DEC2.format(v)} / 10`;
    case "ENS_CARGA": return `${fmtInt(v)} h/semestre`;
    case "PESQ_PROJETOS": return `${fmtInt(v)} projeto${Math.round(v) === 1 ? "" : "s"}`;
    case "PESQ_IC": return `${fmtInt(v)} orientaç${Math.round(v) === 1 ? "ão" : "ões"}`;
    case "PESQ_GRUPO": return v >= 1 ? "Sim" : "Não";
    case "EXT_ACOES": return `${fmtInt(v)} pts de ação`;
    case "EXT_DISCENTES": return `${fmtInt(v)} discentes`;
    case "DIG_PERFIL": return `${fmtInt(v * 5)} de 5 campos`;
    case "DIG_LATTES": return PCT.format(v);
    case "DIG_CANAIS": return v >= 1 ? "Sim" : "Não";
    default: return DEC3.format(v);
  }
}

const NIVEL: Record<string, string> = {
  UNIDADE: "o próprio departamento",
  CENTRO: "o centro inteiro (departamento com menos de 5 docentes)",
  INSTITUICAO: "toda a UFRN (unidade sem centro identificado ou muito pequena)",
};

const ROTULO_DENTRO = new Set<Dimensao>(["ensino", "pesquisa", "extensao"]); // branco; digital (amarelo) usa preto

export function ModalCalculo({
  siape,
  metadados,
  catalogoSelos,
  onFechar,
}: {
  siape: string;
  metadados: Metadados;
  catalogoSelos: Map<string, Selo>;
  onFechar: () => void;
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
      className="m-auto max-h-[92vh] w-[min(56rem,calc(100vw-1rem))] overflow-hidden rounded-2xl border border-hair bg-surface p-0 text-ink shadow-2xl backdrop:bg-black/50"
    >
      <div className="max-h-[92vh] overflow-y-auto">
        <div className="sticky top-0 z-10 flex items-start justify-between gap-4 border-b border-hair bg-surface px-5 py-4">
          <div className="min-w-0">
            <p className="text-xs uppercase tracking-wide text-ink-2">Como essa nota foi calculada</p>
            <h2 id="titulo-calculo" className="truncate text-lg font-semibold">{doc?.nome ?? "Carregando…"}</h2>
            {doc && (
              <p className="truncate text-sm text-ink-2">
                {nomeUnidade(doc.unidade.nome)}{doc.centro.sigla ? ` · ${doc.centro.sigla}` : ""}
              </p>
            )}
          </div>
          <button type="button" autoFocus onClick={() => ref.current?.close()}
            className="rounded-md p-1.5 text-ink-2 hover:bg-plane focus-visible:outline-2 focus-visible:outline-link" aria-label="Fechar">
            <IconeX width={20} height={20} />
          </button>
        </div>

        {erro && <p className="p-5 text-sm">Não foi possível carregar o detalhe ({erro}).</p>}
        {!doc && !erro && <div className="grid gap-3 p-5" aria-busy="true">{[1, 2, 3].map((i) => <div key={i} className="h-16 animate-pulse rounded-lg bg-plane" />)}</div>}
        {doc && <Conteudo doc={doc} metadados={metadados} indicadores={indicadores} catalogoSelos={catalogoSelos} />}
      </div>
    </dialog>
  );
}

function Conteudo({ doc, metadados, indicadores, catalogoSelos }: {
  doc: DocenteDetalhe; metadados: Metadados; indicadores: Map<string, Indicador>; catalogoSelos: Map<string, Selo>;
}) {
  const pesos = metadados.metodologia.pesos;
  const pontos = Object.fromEntries(DIMENSOES.map((d) => {
    const n = doc.notas[d];
    return [d, n == null ? null : n * doc.pesos_efetivos[d]];
  })) as Record<Dimensao, number | null>;
  const redistribuiu = DIMENSOES.some((d) => Math.abs(doc.pesos_efetivos[d] - pesos[d.toUpperCase() as keyof typeof pesos]) > 0.0005);
  const porDim = new Map<Dimensao, Componente[]>();
  for (const c of doc.componentes) {
    const d = CODIGO_DIMENSAO[c.dimensao];
    porDim.set(d, [...(porDim.get(d) ?? []), c]);
  }
  const flags = explicacaoFlags(doc.flags);

  return (
    <div className="grid gap-6 px-5 py-5">
      {/* ---------- placar ---------- */}
      <section className="grid gap-3 sm:grid-cols-[auto_1fr] sm:items-center">
        <div>
          <div className="text-5xl font-semibold leading-none tracking-tight">{fmt1(doc.score)}</div>
          <div className="mt-1 text-xs text-ink-2">score de 0 a 100</div>
        </div>
        <div className="grid gap-1.5 sm:justify-items-end">
          <Estrelas n={doc.estrelas} rotulo={doc.classificacao} />
          <p className="text-sm text-ink-2">
            {doc.posicao_geral ? <>{fmtInt(doc.posicao_geral)}º geral · {fmtInt(doc.posicao_unidade)}º no departamento · percentil {fmt1(doc.percentil)}</> : "Fora da ordenação (cedido)"}
          </p>
          <p className="text-xs text-ink-2">
            Confiança da nota: <strong className="text-ink">{doc.confianca != null ? PCT.format(doc.confianca) : "—"}</strong>
            {" "}(quanta evidência sustenta o número)
          </p>
          <ListaSelos codigos={doc.selos} catalogo={catalogoSelos} />
        </div>
      </section>

      {/* ---------- composição ---------- */}
      <section aria-labelledby="h-composicao" className="grid gap-3">
        <h3 id="h-composicao" className="text-sm font-semibold">1. De onde vêm os {fmt1(doc.score)} pontos</h3>
        <div className="relative h-7 w-full overflow-hidden rounded trilho-neutro" role="img"
          aria-label={[...DIMENSOES.map((d) => `${NOME_DIMENSAO[d]}: ${pontos[d] == null ? "não se aplica" : `${fmt1(pontos[d])} pontos`}`),
            ...((doc.bonus_gestao ?? 0) > 0 ? [`Bônus de direção/chefia: ${fmt1(doc.bonus_gestao)} pontos`] : [])].join("; ")}>
          <div className="flex h-full gap-[2px]">
            {DIMENSOES.filter((d) => (pontos[d] ?? 0) > 0).map((d) => {
              const w = pontos[d] as number;
              return (
                <div key={d} className={`barra-dado flex h-full items-center rounded px-1.5 ${CLASSE_COR[d]}`} style={{ width: `${w}%` }}
                  title={`${NOME_DIMENSAO[d]}: ${fmt1(w)} pontos`}>
                  {w >= 7 && (
                    <span className={`num text-xs font-semibold ${ROTULO_DENTRO.has(d) ? "text-white" : "text-[#0b0b0b]"}`}>{fmt1(w)}</span>
                  )}
                </div>
              );
            })}
            {(doc.bonus_gestao ?? 0) > 0 && (
              <div className="barra-dado flex h-full items-center rounded bg-neutral-bar px-1.5" style={{ width: `${doc.bonus_gestao}%` }}
                title={`Bônus de direção/chefia: ${fmt1(doc.bonus_gestao)} pontos`}>
                {(doc.bonus_gestao ?? 0) >= 7 && <span className="num text-xs font-semibold text-surface">{fmt1(doc.bonus_gestao)}</span>}
              </div>
            )}
          </div>
        </div>
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2" aria-label="Legenda">
          {DIMENSOES.map((d) => (
            <li key={d} className="inline-flex items-center gap-1.5">
              <span className={`inline-block h-2.5 w-2.5 rounded-sm ${pontos[d] == null ? "border border-axis" : CLASSE_COR[d]}`} aria-hidden />
              {NOME_DIMENSAO[d]}{pontos[d] == null ? " (não se aplica)" : ""}
            </li>
          ))}
          {(doc.bonus_gestao ?? 0) > 0 && (
            <li className="inline-flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm bg-neutral-bar" aria-hidden />Bônus de direção/chefia</li>
          )}
          <li className="inline-flex items-center gap-1.5"><span className="inline-block h-2.5 w-2.5 rounded-sm trilho-neutro" aria-hidden />até 100</li>
        </ul>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <caption className="sr-only">Nota por dimensão, peso e pontos</caption>
            <thead className="text-left text-xs text-ink-2">
              <tr className="border-b border-hair">
                <th className="py-1.5 pr-2 font-medium">Dimensão</th>
                <th className="py-1.5 pr-2 text-right font-medium">Nota (0–100)</th>
                <th className="hidden py-1.5 pr-2 text-right font-medium sm:table-cell">Peso</th>
                <th className="py-1.5 pr-2 text-right font-medium">Peso aplicado</th>
                <th className="py-1.5 text-right font-medium">Pontos</th>
              </tr>
            </thead>
            <tbody className="num">
              {DIMENSOES.map((d) => (
                <tr key={d} className="border-b border-hair">
                  <td className="py-1.5 pr-2"><span className={`mr-2 inline-block h-2.5 w-2.5 rounded-sm ${CLASSE_COR[d]}`} aria-hidden />{NOME_DIMENSAO[d]}</td>
                  <td className="py-1.5 pr-2 text-right">{doc.notas[d] == null ? <span className="text-ink-2">não se aplica</span> : fmt1(doc.notas[d])}</td>
                  <td className="hidden py-1.5 pr-2 text-right text-ink-2 sm:table-cell">{PCT.format(pesos[d.toUpperCase() as keyof typeof pesos])}</td>
                  <td className="py-1.5 pr-2 text-right">{fmt1(doc.pesos_efetivos[d] * 100)}%</td>
                  <td className="py-1.5 text-right font-medium">{pontos[d] == null ? "—" : fmt1(pontos[d])}</td>
                </tr>
              ))}
              {(doc.bonus_gestao ?? 0) > 0 && (
                <tr className="border-b border-hair">
                  <td className="py-1.5 pr-2" colSpan={3}>
                    <span className="mr-2 inline-block h-2.5 w-2.5 rounded-sm bg-neutral-bar" aria-hidden />
                    Bônus de direção/chefia (+{fmtInt(metadados.metodologia.bonus_gestao)} pontos, teto 100)
                  </td>
                  <td className="hidden sm:table-cell" />
                  <td className="py-1.5 text-right font-medium">+{fmt1(doc.bonus_gestao)}</td>
                </tr>
              )}
              <tr>
                <td className="py-1.5 pr-2 font-semibold" colSpan={3}>Score</td><td className="hidden sm:table-cell" />
                <td className="py-1.5 text-right font-semibold">{fmt1(doc.score)}</td>
              </tr>
            </tbody>
          </table>
        </div>
        {redistribuiu && (
          <p className="rounded-lg bg-plane p-3 text-xs leading-relaxed">
            <strong>Peso redistribuído.</strong> Uma dimensão sem dado aplicável não vira zero: ela sai da conta,
            e o peso dela é dividido proporcionalmente entre as outras.
          </p>
        )}
      </section>

      {/* ---------- indicadores ---------- */}
      <section aria-labelledby="h-ind" className="grid gap-4">
        <div>
          <h3 id="h-ind" className="text-sm font-semibold">2. Indicadores de cada dimensão</h3>
          <p className="mt-1 text-xs leading-relaxed text-ink-2">
            Cada valor é comparado com {NIVEL[doc.normalizacao.nivel]}. A régua vai do percentil 5 (vale 0) ao
            percentil 95 (vale 100) do grupo: quem fica acima do p95 recebe 100, quem fica abaixo do p5 recebe 0.
          </p>
        </div>
        {DIMENSOES.map((d) => {
          const comps = porDim.get(d) ?? [];
          if (!comps.length) return null;
          return (
            <div key={d} className="grid gap-1.5">
              <h4 className="flex items-center gap-2 text-sm font-medium">
                <span className={`inline-block h-2.5 w-2.5 rounded-sm ${CLASSE_COR[d]}`} aria-hidden />
                {NOME_DIMENSAO[d]}
                <span className="font-normal text-ink-2">· nota {doc.notas[d] == null ? "não se aplica" : fmt1(doc.notas[d])}</span>
              </h4>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[30rem] text-sm sm:min-w-[40rem]">
                  <thead className="text-left text-xs text-ink-2">
                    <tr className="border-b border-hair">
                      <th className="py-1 pr-2 font-medium">Indicador</th>
                      <th className="py-1 pr-2 font-medium">Valor</th>
                      <th className="py-1 pr-2 font-medium">Régua do grupo (p5 → p95)</th>
                      <th className="py-1 pr-2 text-right font-medium">Normalizado</th>
                      <th className="hidden py-1 pr-2 text-right font-medium sm:table-cell">Peso na dimensão</th>
                      <th className="py-1 text-right font-medium">Pontos</th>
                    </tr>
                  </thead>
                  <tbody className="num align-top">
                    {comps.map((c) => {
                      const ind = indicadores.get(c.codigo);
                      const t = ind?.transformacao ?? "LINEAR";
                      return (
                        <tr key={c.codigo} className="border-b border-hair">
                          <td className="py-1.5 pr-2">
                            <span title={ind?.descricao}>{ind?.nome ?? c.codigo}</span>
                            {c.observacao && <p className="mt-0.5 font-sans text-xs text-ink-2">{c.observacao}</p>}
                          </td>
                          <td className="py-1.5 pr-2">{valorLegivel(c.codigo, c.valor_bruto)}</td>
                          <td className="py-1.5 pr-2 text-ink-2">
                            {c.grupo_min == null ? "—" : `${valorLegivel(c.codigo, limiteOriginal(c.grupo_min, t))} → ${valorLegivel(c.codigo, limiteOriginal(c.grupo_max, t))}`}
                          </td>
                          <td className="py-1.5 pr-2 text-right">{c.normalizado == null ? <span className="text-ink-2">n/a</span> : fmt1(c.normalizado)}</td>
                          <td className="hidden py-1.5 pr-2 text-right text-ink-2 sm:table-cell">{PCT.format(c.peso_na_dimensao)}</td>
                          <td className="py-1.5 text-right font-medium">{c.pontos == null ? "—" : fmt1(c.pontos)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          );
        })}
        <p className="text-xs text-ink-2">
          Contagens usam log(1 + x): passar de 0 para 3 pesa mais do que de 20 para 23. A avaliação discente de cada turma
          é puxada para a média do departamento quanto menor a turma (k = {fmtInt(metadados.metodologia.k_prior)}).
        </p>
      </section>

      {/* ---------- contexto ---------- */}
      <section aria-labelledby="h-ctx" className="grid gap-2">
        <h3 id="h-ctx" className="text-sm font-semibold">3. Contexto considerado</h3>
        <ul className="grid gap-1 text-sm">
          <li>Janela: {metadados.periodos[0]} a {metadados.periodos.at(-1)} ({doc.resumo.semestres_disponiveis} de {metadados.periodos.length} semestres disponíveis para ensino)</li>
          <li>Turmas: {fmtInt(doc.resumo.turmas)} ({fmtInt(doc.resumo.turmas_avaliadas)} com avaliação, {fmtInt(doc.resumo.discentes_avaliadores)} discentes nessas turmas)</li>
          {flags.map((f) => <li key={f}>{f}</li>)}
        </ul>
        <div className="flex flex-wrap gap-3 pt-1 text-sm">
          <a href={doc.url_sigaa} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-link underline">
            Perfil público no SIGAA <IconeSaida width={13} height={13} />
          </a>
          <a href="/metodologia/" className="text-link underline">Metodologia completa</a>
        </div>
      </section>
    </div>
  );
}
