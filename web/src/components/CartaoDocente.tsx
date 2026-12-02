import { fmt1, fmtInt, nomeUnidade, NOME_DIMENSAO, type Ordenacao } from "@/lib/ranking";
import type { Docente, Selo } from "@/lib/tipos";
import { BarrasDimensao } from "./BarrasDimensao";
import { Estrelas } from "./Estrelas";
import { IconeCalculo } from "./Icones";
import { ListaFlags, ListaSelos } from "./Selos";

export function CartaoDocente({
  d,
  ordenar,
  posicaoLista,
  catalogoSelos,
  onAbrir,
}: {
  d: Docente;
  ordenar: Ordenacao;
  posicaoLista: number | undefined;
  catalogoSelos: Map<string, Selo>;
  onAbrir: (siape: string) => void;
}) {
  const porDimensao = ordenar !== "score";
  const posicao = porDimensao ? posicaoLista : d.posicao_geral;
  return (
    <article className="flex min-w-0 flex-col gap-3 rounded-xl border border-hair bg-surface p-4 shadow-[0_1px_0_var(--ring)]">
      <header className="flex items-start gap-3">
        <div className="min-w-[3.25rem] text-center" aria-label={posicao ? `Posição ${posicao}` : "Sem posição"}>
          <div className="num text-xl font-semibold leading-none">{posicao ? `${posicao}º` : "—"}</div>
          <div className="mt-1 text-[11px] leading-tight text-ink-2">
            {porDimensao ? `em ${NOME_DIMENSAO[ordenar]}` : "geral"}
          </div>
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="line-clamp-2 text-base font-semibold leading-snug" title={d.nome}>{d.nome}</h3>
          <p className="line-clamp-2 text-xs text-ink-2" title={nomeUnidade(d.unidade.nome)}>
            {nomeUnidade(d.unidade.nome)}
            {d.centro.sigla ? ` · ${d.centro.sigla}` : ""}
          </p>
          <div className="mt-1.5"><Estrelas n={d.estrelas} rotulo={d.classificacao} tamanho={14} /></div>
        </div>
        <div className="text-right">
          <div className="text-3xl font-semibold leading-none tracking-tight">{fmt1(d.score)}</div>
          <div className="mt-1 text-[11px] text-ink-2">de 100</div>
        </div>
      </header>

      <BarrasDimensao notas={d.notas} destaque={porDimensao ? ordenar : null} compacto />

      <ListaSelos codigos={d.selos} catalogo={catalogoSelos} />
      <ListaFlags flags={d.flags} />

      <footer className="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-hair pt-3">
        <span className="text-xs text-ink-2">
          {d.posicao_unidade ? <>{fmtInt(d.posicao_unidade)}º no departamento</> : "Fora da ordenação"}
        </span>
        <button
          type="button"
          onClick={() => onAbrir(d.siape)}
          className="inline-flex items-center gap-1.5 rounded-md border border-hair px-2.5 py-1.5 text-xs font-medium hover:bg-plane focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-link"
        >
          <IconeCalculo width={14} height={14} />
          Como essa nota foi calculada
        </button>
      </footer>
    </article>
  );
}
