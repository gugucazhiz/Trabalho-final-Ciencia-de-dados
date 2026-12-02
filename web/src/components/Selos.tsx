import type { Flags, Selo } from "@/lib/tipos";

/** Selos de conquista: caixa em tinta preta, "◆ TRIPÉ UNIVERSITÁRIO". */
export function ListaSelos({ codigos, catalogo, gestao = false }: { codigos: string[]; catalogo: Map<string, Selo>; gestao?: boolean }) {
  const visiveis = codigos.filter((c) => c !== "GESTAO" && c !== "INGRESSO_RECENTE");
  if (!visiveis.length && !gestao) return null;
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Selos">
      {visiveis.map((c) => {
        const selo = catalogo.get(c);
        return (
          <li key={c} title={selo?.criterio}
            className="rotulo inline-flex items-center gap-1.5 border border-hair px-2 py-0.5 text-[10.5px] font-semibold">
            <span aria-hidden className="text-ouro">◆</span>{selo?.nome ?? c}
          </li>
        );
      })}
      {gestao && (
        <li title={FLAGS[2].dica} className="rotulo inline-flex items-center border border-hair px-2 py-0.5 text-[10.5px] font-semibold">
          Direção/chefia
        </li>
      )}
    </ul>
  );
}

const FLAGS: { chave: keyof Flags; rotulo: string; dica: string }[] = [
  { chave: "flag_afastado_capacitacao", rotulo: "Afastamento p/ capacitação",
    dica: "Semestres afastados não entram na divisão da carga didática." },
  { chave: "flag_licenca_prolongada", rotulo: "Licença",
    dica: "Semestres de licença não entram na divisão da carga didática." },
  { chave: "flag_cargo_gestao", rotulo: "Direção/chefia",
    dica: "Direção ou chefia por 180 dias ou mais: carga didática não é cobrada e o score recebe +5 pontos (teto 100)." },
  { chave: "flag_ingresso_recente", rotulo: "Ingresso recente",
    dica: "Admitido há menos de 2 anos: histórico ainda curto." },
  { chave: "flag_cedido", rotulo: "Cedido",
    dica: "Cedido a outro órgão: sem posição e sem estrelas." },
];

/** Situações funcionais: anotação datilografada em caixa tracejada. Direção/chefia vai junto dos selos. */
export function ListaFlags({ flags }: { flags: Flags }) {
  const ativas = FLAGS.filter((f) => flags[f.chave] && f.chave !== "flag_cargo_gestao");
  if (!ativas.length) return null;
  return (
    <ul className="flex flex-wrap gap-1.5" aria-label="Situações consideradas no cálculo">
      {ativas.map(({ chave, rotulo, dica }) => (
        <li key={chave} title={dica} className="maquina border border-dashed border-ink-2 px-2 py-0.5 text-[11.5px] text-ink-2">
          {rotulo}
        </li>
      ))}
    </ul>
  );
}

export function explicacaoFlags(flags: Flags): string[] {
  return FLAGS.filter((f) => flags[f.chave]).map((f) => `${f.rotulo}: ${f.dica}`);
}
