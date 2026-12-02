import { fmt1, NOME_DIMENSAO } from "@/lib/ranking";
import { DIMENSOES, type Dimensao } from "@/lib/tipos";

export const CLASSE_COR: Record<Dimensao, string> = {
  ensino: "bg-ensino",
  pesquisa: "bg-pesquisa",
  extensao: "bg-extensao",
  digital: "bg-digital",
};

/** Hachura de gravura de cada dimensão: segundo canal, além de cor e rótulo. */
export const HACHURA: Record<Dimensao, string> = {
  ensino: "hachura-ensino",
  pesquisa: "hachura-pesquisa",
  extensao: "hachura-extensao",
  digital: "hachura-digital",
};

/** Amostra de legenda: cor + hachura. */
export function Amostra({ d, className = "" }: { d: Dimensao; className?: string }) {
  return <span className={`inline-block h-3 w-3 shrink-0 border border-hair ${CLASSE_COR[d]} ${HACHURA[d]} ${className}`} aria-hidden />;
}

/**
 * Medidores 0–100, um por dimensão, nos cartões: barra em vermelho de carimbo com a hachura da
 * dimensão, rótulo à esquerda e número à direita. NULL = "não se aplica": trilho tracejado, sem barra.
 */
export function BarrasDimensao({ notas, destaque }: { notas: Record<Dimensao, number | null>; destaque?: Dimensao | null }) {
  return (
    <dl className="grid gap-1.5">
      {DIMENSOES.map((d) => {
        const v = notas[d];
        return (
          <div key={d} className="grid grid-cols-[6.6rem_1fr_2.4rem] items-center gap-2">
            <dt className={`rotulo text-[11px] ${destaque === d ? "font-semibold underline underline-offset-4" : ""}`}>{NOME_DIMENSAO[d]}</dt>
            <dd className="contents">
              <span
                className={`relative block h-3 ${v == null ? "trilho-vazio" : "trilho"}`}
                role="img"
                aria-label={v == null ? `${NOME_DIMENSAO[d]}: não se aplica` : `${NOME_DIMENSAO[d]}: ${fmt1(v)} de 100`}
              >
                {v != null && (
                  <span
                    className={`barra-dado anima-largura absolute inset-y-0 left-0 bg-stamp ${HACHURA[d]}`}
                    style={{ width: `${Math.max(v, 0)}%` }}
                  />
                )}
              </span>
              <span className="maquina num text-right text-[13px] font-bold text-stamp">
                {v == null ? <i className="font-normal text-ink-2">n/a</i> : fmt1(v)}
              </span>
            </dd>
          </div>
        );
      })}
    </dl>
  );
}
