"use client";

import { useCallback, useDeferredValue, useEffect, useMemo, useState } from "react";
import {
  FILTROS_PADRAO, NOME_DIMENSAO, filtrar, filtrosDaUrl, opcoesCentros, opcoesUnidades, posicoesNaLista, urlDosFiltros,
  type Filtros,
} from "@/lib/ranking";
import type { Resumo } from "@/lib/tipos";
import { CartaoDocente } from "./CartaoDocente";
import { TituloEntreFiletes } from "./Editorial";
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
  // "1ª de 24 no departamento": quantos docentes ordenados há em cada unidade
  const tamanhoUnidade = useMemo(() => {
    const m = new Map<number, number>();
    for (const d of docentes ?? []) if (d.posicao_unidade != null) m.set(d.unidade.id, (m.get(d.unidade.id) ?? 0) + 1);
    return m;
  }, [docentes]);

  if (erro) {
    return <p className="carimbo bg-surface p-6 text-sm">Não foi possível carregar o ranking ({erro}). Recarregue a página.</p>;
  }
  if (!dados) {
    return (
      <div className="grid gap-6" aria-busy="true" aria-label="Carregando ranking">
        <p className="maquina text-center text-sm text-ink-2">Rodando as prensas… carregando a edição.</p>
        <div className="h-28 animate-pulse border border-hair bg-surface/60" />
        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }, (_, i) => <div key={i} className="moldura h-80 animate-pulse bg-surface/60" />)}
        </div>
      </div>
    );
  }

  const m = dados.metadados;
  const visiveis = lista.slice(0, limite);
  const filtrado = !!(filtros.busca || filtros.centro || filtros.unidade || filtros.etiqueta || filtros.estrelas.length);
  return (
    <div className="grid gap-10">
      <PainelResumo
        lista={lista}
        faixas={m.faixas}
        filtrado={filtrado}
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

      <section aria-labelledby="docentes" className="grid gap-6">
        <TituloEntreFiletes
          id="docentes"
          titulo={`Os docentes · por ${filtros.ordenar === "score" ? "nota geral" : NOME_DIMENSAO[filtros.ordenar]}`}
          legenda={
            lista.length === 0
              ? "Nenhum docente encontrado com esses filtros."
              : `${lista.length.toLocaleString("pt-BR")} docentes${filtros.estrelas.length > 0 ? ` · ${[...filtros.estrelas].sort().reverse().join(", ")} estrelas` : ""}.`
          }
        />

        <ol className="grid gap-x-6 gap-y-8 md:grid-cols-2 xl:grid-cols-3">
          {visiveis.map((d) => (
            <li key={d.siape} className="contents">
              <CartaoDocente d={d} ordenar={filtros.ordenar} posicaoLista={posicoes.get(d.siape)}
                tamanhoDepartamento={tamanhoUnidade.get(d.unidade.id)} catalogoSelos={catalogoSelos} onAbrir={abrir} />
            </li>
          ))}
        </ol>

        {lista.length > 0 && (
          <div className="grid justify-items-center gap-2 pt-2">
            {lista.length > limite && (
              <button type="button" onClick={() => setLimite((l) => l + PAGINA)}
                className="rotulo bg-ink px-7 py-3 text-[13px] font-semibold tracking-[0.16em] text-ouro-tinta hover:opacity-90">
                Mostrar mais
              </button>
            )}
            <p className="text-sm italic">
              {lista.length > limite ? "Continua na próxima página · " : "Fim da edição · "}
              exibindo {visiveis.length.toLocaleString("pt-BR")} de {lista.length.toLocaleString("pt-BR")}
            </p>
          </div>
        )}
      </section>

      {aberto && (
        <ModalCalculo key={aberto} siape={aberto} metadados={m} catalogoSelos={catalogoSelos} onFechar={() => abrir(null)} />
      )}
    </div>
  );
}
