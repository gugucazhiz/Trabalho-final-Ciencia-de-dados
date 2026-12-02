import { fmt1, nomeUnidade, NOME_ORDENACAO, type Ordenacao } from "@/lib/ranking";
import type { Agregado, Docente, Selo } from "@/lib/tipos";
import { BarrasDimensao } from "./BarrasDimensao";
import { numeroEdicao, ordinal } from "./Editorial";
import { Estrelas, RotuloEstrelas } from "./Estrelas";
import { Louro } from "./Gravuras";
import { ListaFlags, ListaSelos } from "./Selos";

export function CartaoDocente({
  d,
  ordenar,
  posicaoLista,
  tamanhoDepartamento,
  catalogoSelos,
  onAbrir,
  relatos,
}: {
  d: Docente;
  ordenar: Ordenacao;
  posicaoLista: number | undefined;
  tamanhoDepartamento: number | undefined;
  catalogoSelos: Map<string, Selo>;
  onAbrir: (siape: string) => void;
  relatos: Agregado | null | undefined; // undefined = ainda carregando / API fora
}) {
  const porDimensao = ordenar !== "score";
  const posicao = porDimensao ? posicaoLista : d.posicao_geral;
  const excelencia = d.estrelas === 5;
  return (
    <article className={`${excelencia ? "moldura-destaque" : "moldura"} relative flex min-w-0 flex-col gap-3 bg-surface px-5 pt-4 pb-5`}>
      {excelencia && (
        <Louro width={30} height={30} className="absolute -top-[19px] left-1/2 -translate-x-1/2 bg-plane px-1 text-ouro" />
      )}
      <header className="grid gap-2.5">
        {d.elegivel ? (
          <p className="maquina flex flex-wrap items-baseline justify-between gap-x-3 text-[12px]">
            <span className="font-bold tracking-wider" aria-label={posicao ? `Posição ${posicao}${porDimensao ? ` em ${NOME_ORDENACAO[ordenar]}` : " geral"}` : "Sem posição"}>
              Nº {numeroEdicao(posicao)}{porDimensao && <span className="font-normal"> · em {NOME_ORDENACAO[ordenar]}</span>}
            </span>
            {d.posicao_unidade != null && (
              <span className="text-ink-2">
                {ordinal(d.posicao_unidade)}{tamanhoDepartamento ? ` de ${tamanhoDepartamento}` : ""} no departamento
              </span>
            )}
          </p>
        ) : (
          <p className="carimbo rotulo w-fit px-2 py-0.5 text-[11px] font-semibold">Fora da ordenação</p>
        )}
        <div className="border-b-[3px] border-double border-hair pb-2.5">
          <h3 className="titulo line-clamp-2 text-[1.3rem] leading-tight font-bold" title={d.nome}>{d.nome}</h3>
          <p className="mt-0.5 line-clamp-2 text-[13px] italic text-ink-2" title={nomeUnidade(d.unidade.nome)}>
            {nomeUnidade(d.unidade.nome)}
            {d.centro.sigla ? ` · ${d.centro.sigla}` : ""}
          </p>
        </div>
      </header>

      <div className="flex items-end justify-between gap-3">
        <div className="grid gap-1">
          {d.estrelas != null ? (
            <>
              <Estrelas n={d.estrelas} tamanho={19} />
              <RotuloEstrelas n={d.estrelas} rotulo={d.classificacao} />
            </>
          ) : (
            <p className="maquina max-w-[11rem] text-[12px] leading-snug text-ink-2">Sem estrelas e sem posição no ranking.</p>
          )}
        </div>
        <div className="text-right leading-none">
          <div className="titulo num text-[3.1rem] font-black tracking-tight">{fmt1(d.score)}</div>
          <div className="maquina mt-1.5 text-[11px] text-ink-2">de 100 pontos</div>
        </div>
      </div>

      <BarrasDimensao notas={d.notas} destaque={porDimensao && ordenar !== "aprovacao" ? ordenar : null} />

      <ListaSelos codigos={d.selos} catalogo={catalogoSelos} gestao={d.flags.flag_cargo_gestao} />
      <ListaFlags flags={d.flags} />

      {relatos !== undefined && (
        <p className="maquina flex flex-wrap items-baseline gap-x-1.5 border-t border-dotted border-ink-2 pt-2 text-[12px] text-ink-2"
          title="Relatos anônimos de estudantes. Não entram na nota.">
          <span className="rotulo text-[10.5px] text-ink">Relatos de estudantes:</span>
          {relatos && relatos.total > 0
            ? <><strong className="text-ink">{fmt1(relatos.taxa_aprovacao)}% aprovação</strong> · {relatos.total} relato{relatos.total === 1 ? "" : "s"}</>
            : <i>nenhum ainda</i>}
        </p>
      )}

      <button
        type="button"
        onClick={() => onAbrir(d.siape)}
        className="rotulo mt-auto border border-hair px-3 py-2.5 text-[11.5px] font-semibold tracking-[0.16em] hover:bg-ink hover:text-surface"
      >
        Como essa nota foi calculada <span aria-hidden>→</span>
      </button>
    </article>
  );
}
