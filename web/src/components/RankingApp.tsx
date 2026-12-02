"use client";

import { useCallback, useDeferredValue, useEffect, useMemo, useState } from "react";
import {
  FILTROS_PADRAO, filtrar, filtrosDaUrl, opcoesCentros, opcoesUnidades, posicoesNaLista, urlDosFiltros,
  type Filtros,
} from "@/lib/ranking";
import type { Resumo } from "@/lib/tipos";
import { CartaoDocente } from "./CartaoDocente";
import { BarraFiltros } from "./Filtros";
import { ModalCalculo } from "./ModalCalculo";
import { PainelResumo } from "./PainelResumo";

const PAGINA = 48;

export function RankingApp() {
  const [dados, setDados] = useState<Resumo | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [filtros, setFiltros] = useState<Filtros>(FILTROS_PADRAO);
  const [aberto, setAberto] = useState<string | null>(null);
  const [limite, setLimite] = useState(PAGINA);

  useEffect(() => {
    const ctrl = new AbortController();
    fetch("/data/ranking_resumo.json", { signal: ctrl.signal })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<Resumo>;
      })
      .then((json) => {
        const daUrl = filtrosDaUrl(window.location.search);
        setFiltros(daUrl.filtros);
        setAberto(daUrl.aberto);
        setDados(json);
      })
      .catch((e: unknown) => {
        if (!ctrl.signal.aborted) setErro(e instanceof Error ? e.message : String(e));
      });
    return () => ctrl.abort();
  }, []);

  const sincronizarUrl = useCallback((f: Filtros, d: string | null) => {
    window.history.replaceState(null, "", `${window.location.pathname}${urlDosFiltros(f, d)}`);
  }, []);

  const mudar = useCallback((parcial: Partial<Filtros>) => {
    setFiltros((atual) => {
      const novo = { ...atual, ...parcial };
      sincronizarUrl(novo, aberto);
      return novo;
    });
    setLimite(PAGINA);
  }, [aberto, sincronizarUrl]);

  const abrir = useCallback((siape: string | null) => {
    setAberto(siape);
    sincronizarUrl(filtros, siape);
  }, [filtros, sincronizarUrl]);

  const buscaAdiada = useDeferredValue(filtros.busca);
  const filtrosEfetivos = useMemo(() => ({ ...filtros, busca: buscaAdiada }), [filtros, buscaAdiada]);

  const docentes = dados?.docentes;
  const lista = useMemo(() => (docentes ? filtrar(docentes, filtrosEfetivos) : []), [docentes, filtrosEfetivos]);
  const posicoes = useMemo(() => posicoesNaLista(lista, filtros.ordenar), [lista, filtros.ordenar]);
  const centros = useMemo(() => (docentes ? opcoesCentros(docentes) : []), [docentes]);
  const unidades = useMemo(() => (docentes ? opcoesUnidades(docentes, filtros.centro) : []), [docentes, filtros.centro]);
  const catalogoSelos = useMemo(() => new Map((dados?.metadados.selos ?? []).map((s) => [s.codigo, s])), [dados]);

  if (erro) {
    return <p className="rounded-xl border border-hair bg-surface p-6 text-sm">Não foi possível carregar o ranking ({erro}).</p>;
  }
  if (!dados) {
    return (
      <div className="grid gap-4" aria-busy="true" aria-label="Carregando ranking">
        <div className="h-40 animate-pulse rounded-xl bg-surface" />
        <div className="h-14 animate-pulse rounded-xl bg-surface" />
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => <div key={i} className="h-64 animate-pulse rounded-xl bg-surface" />)}
        </div>
      </div>
    );
  }

  const m = dados.metadados;
  const visiveis = lista.slice(0, limite);
  return (
    <div className="grid gap-4">
      <p className="text-sm text-ink-2">
        {m.ciclo} · semestres {m.periodos[0]} a {m.periodos.at(-1)} · metodologia v{m.metodologia.versao}
        {m.fonte === "simulada" && <strong className="ml-2 text-ink">DADOS SIMULADOS</strong>}
      </p>

      <PainelResumo
        lista={lista}
        faixas={m.faixas}
        estrelasAtivas={filtros.estrelas}
        onAlternarEstrela={(n) =>
          mudar({ estrelas: filtros.estrelas.includes(n) ? filtros.estrelas.filter((e) => e !== n) : [...filtros.estrelas, n] })}
      />

      <BarraFiltros
        filtros={filtros}
        centros={centros}
        unidades={unidades}
        selos={m.selos}
        onMudar={mudar}
        onLimpar={() => mudar(FILTROS_PADRAO)}
      />

      <p className="text-sm text-ink-2" aria-live="polite">
        {lista.length === 0 ? "Nenhum docente encontrado com esses filtros." : `${lista.length.toLocaleString("pt-BR")} docentes`}
        {filtros.estrelas.length > 0 && ` · ${[...filtros.estrelas].sort().reverse().join(", ")} estrelas`}
      </p>

      <ol className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {visiveis.map((d) => (
          <li key={d.siape} className="contents">
            <CartaoDocente d={d} ordenar={filtros.ordenar} posicaoLista={posicoes.get(d.siape)}
              catalogoSelos={catalogoSelos} onAbrir={abrir} />
          </li>
        ))}
      </ol>

      {lista.length > limite && (
        <button type="button" onClick={() => setLimite((l) => l + PAGINA)}
          className="mx-auto rounded-md border border-hair bg-surface px-4 py-2 text-sm hover:bg-plane">
          Mostrar mais ({(lista.length - limite).toLocaleString("pt-BR")} restantes)
        </button>
      )}

      {aberto && (
        <ModalCalculo key={aberto} siape={aberto} metadados={m} catalogoSelos={catalogoSelos} onFechar={() => abrir(null)} />
      )}
    </div>
  );
}
