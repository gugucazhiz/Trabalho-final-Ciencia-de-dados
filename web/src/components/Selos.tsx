import type { Flags, Selo } from "@/lib/tipos";
import { ICONE_SELO, IconeAviao, IconeCoracao, IconePasta, IconeSaida } from "./Icones";

export function ListaSelos({ codigos, catalogo }: { codigos: string[]; catalogo: Map<string, Selo> }) {
  const visiveis = codigos.filter((c) => c !== "GESTAO" && c !== "INGRESSO_RECENTE");
  if (!visiveis.length) return null;
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Selos">
      {visiveis.map((c) => {
        const Icone = ICONE_SELO[c];
        const selo = catalogo.get(c);
        return (
          <li key={c} title={selo?.criterio}
            className="inline-flex items-center gap-1 rounded-full border border-hair bg-surface px-2 py-0.5 text-xs text-ink">
            {Icone && <Icone width={13} height={13} />}
            {selo?.nome ?? c}
          </li>
        );
      })}
    </ul>
  );
}

const FLAGS: { chave: keyof Flags; rotulo: string; dica: string; Icone: typeof IconeAviao }[] = [
  { chave: "flag_afastado_capacitacao", rotulo: "Afastamento p/ capacitação", Icone: IconeAviao,
    dica: "Semestres afastados não entram na divisão da carga didática." },
  { chave: "flag_licenca_prolongada", rotulo: "Licença", Icone: IconeCoracao,
    dica: "Semestres de licença não entram na divisão da carga didática." },
  { chave: "flag_cargo_gestao", rotulo: "Direção/chefia", Icone: IconePasta,
    dica: "Direção ou chefia por 180 dias ou mais: carga didática não é cobrada e o score recebe +5 pontos (teto 100)." },
  { chave: "flag_ingresso_recente", rotulo: "Ingresso recente", Icone: ICONE_SELO.INGRESSO_RECENTE as typeof IconeAviao,
    dica: "Admitido há menos de 2 anos: histórico ainda curto." },
  { chave: "flag_cedido", rotulo: "Cedido · fora do ranking", Icone: IconeSaida,
    dica: "Cedido a outro órgão: sem posição e sem estrelas." },
];

export function ListaFlags({ flags }: { flags: Flags }) {
  const ativas = FLAGS.filter((f) => flags[f.chave]);
  if (!ativas.length) return null;
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Situações consideradas no cálculo">
      {ativas.map(({ chave, rotulo, dica, Icone }) => (
        <li key={chave} title={dica}
          className="inline-flex items-center gap-1 rounded-md bg-plane px-2 py-0.5 text-xs text-ink-2">
          <Icone width={13} height={13} />
          {rotulo}
        </li>
      ))}
    </ul>
  );
}

export function explicacaoFlags(flags: Flags): string[] {
  return FLAGS.filter((f) => flags[f.chave]).map((f) => `${f.rotulo}: ${f.dica}`);
}
