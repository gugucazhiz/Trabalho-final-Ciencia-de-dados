import { fmt1, NOME_DIMENSAO } from "@/lib/ranking";
import { DIMENSOES, type Dimensao } from "@/lib/tipos";

export const CLASSE_COR: Record<Dimensao, string> = {
  ensino: "bg-ensino",
  pesquisa: "bg-pesquisa",
  extensao: "bg-extensao",
  digital: "bg-digital",
};

/**
 * Medidores 0–100, um por dimensão. Trilho = passo mais claro da mesma cor;
 * rótulo e valor em tinta de texto (identidade pela barra ao lado, não pela cor do texto).
 * NULL = "não se aplica": sem barra, com o motivo no texto.
 */
export function BarrasDimensao({
  notas,
  destaque,
  compacto = false,
}: {
  notas: Record<Dimensao, number | null>;
  destaque?: Dimensao | null;
  compacto?: boolean;
}) {
  return (
    <dl className={`grid ${compacto ? "gap-1.5" : "gap-2"}`}>
      {DIMENSOES.map((d) => {
        const v = notas[d];
        return (
          <div key={d} className="grid grid-cols-[6.5rem_1fr_2.75rem] items-center gap-2">
            <dt className={`text-xs ${destaque === d ? "font-semibold text-ink" : "text-ink-2"}`}>{NOME_DIMENSAO[d]}</dt>
            <dd className="contents">
              <span
                className={`relative block h-2 overflow-hidden rounded-full trilho-${d}`}
                role="img"
                aria-label={v == null ? `${NOME_DIMENSAO[d]}: não se aplica` : `${NOME_DIMENSAO[d]}: ${fmt1(v)} de 100`}
              >
                {v != null && (
                  <span
                    className={`barra-dado anima-largura absolute inset-y-0 left-0 rounded-full ${CLASSE_COR[d]}`}
                    style={{ width: `${Math.max(v, 0)}%` }}
                  />
                )}
              </span>
              <span className="num text-right text-xs text-ink">{v == null ? <span className="text-ink-2">n/a</span> : fmt1(v)}</span>
            </dd>
          </div>
        );
      })}
    </dl>
  );
}
