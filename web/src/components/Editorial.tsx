import type { ReactNode } from "react";

/** Título de seção de jornal: filete grosso acima, título em caixa alta, legenda em itálico. */
export function TituloSecao({ id, icone, titulo, legenda }: { id: string; icone?: ReactNode; titulo: ReactNode; legenda?: ReactNode }) {
  return (
    <header className="grid justify-items-center gap-1.5 border-t-2 border-hair pt-6 text-center">
      <h2 id={id} className="titulo inline-flex items-center gap-2.5 text-[clamp(1.25rem,2.6vw,1.6rem)] leading-tight font-black uppercase">
        {icone}
        {titulo}
      </h2>
      {legenda && <p className="text-sm italic">{legenda}</p>}
    </header>
  );
}

/** Título entre filetes: "——— OS DOCENTES · POR NOTA GERAL ———". */
export function TituloEntreFiletes({ id, titulo, legenda }: { id: string; titulo: ReactNode; legenda?: ReactNode }) {
  return (
    <header className="grid gap-1.5 text-center">
      <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-4">
        <span className="h-px bg-hair" aria-hidden />
        <h2 id={id} className="titulo text-[clamp(1.1rem,2.2vw,1.4rem)] leading-tight font-black uppercase">{titulo}</h2>
        <span className="h-px bg-hair" aria-hidden />
      </div>
      {legenda && <p className="text-sm italic" aria-live="polite">{legenda}</p>}
    </header>
  );
}

/** Ordinal feminino (posição): 1ª, 12ª. */
export function ordinal(n: number): string {
  return `${n.toLocaleString("pt-BR")}ª`;
}

/** Nº 0001 */
export function numeroEdicao(n: number | null | undefined): string {
  return n == null ? "—" : String(n).padStart(4, "0");
}
