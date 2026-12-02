"use client";

import { useEffect, useId, useRef, useState } from "react";
import { buscarDisciplinas } from "@/lib/api";
import type { OpcaoDisciplina } from "@/lib/tipos";

/** Campo de busca de disciplina com sugestões da API. Escolhida, vira uma etiqueta removível. */
export function FiltroDisciplina({
  rotuloSelecionada,
  onEscolher,
  className,
}: {
  rotuloSelecionada: string | null; // null = nenhuma escolhida
  onEscolher: (op: OpcaoDisciplina | null) => void;
  className: string;
}) {
  const [texto, setTexto] = useState("");
  const [opcoes, setOpcoes] = useState<OpcaoDisciplina[]>([]);
  const [estado, setEstado] = useState<"" | "buscando" | "erro">("");
  const [ativa, setAtiva] = useState(-1);
  const [aberta, setAberta] = useState(false);
  const idLista = useId();
  const caixa = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const termo = texto.trim();
    if (termo.length < 2) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      setEstado("buscando");
      buscarDisciplinas(termo, ctrl.signal)
        .then((ops) => { setOpcoes(ops); setEstado(""); setAtiva(-1); })
        .catch(() => { if (!ctrl.signal.aborted) setEstado("erro"); });
    }, 250);
    return () => { clearTimeout(t); ctrl.abort(); };
  }, [texto]);

  useEffect(() => {
    const fora = (e: MouseEvent) => { if (!caixa.current?.contains(e.target as Node)) setAberta(false); };
    document.addEventListener("mousedown", fora);
    return () => document.removeEventListener("mousedown", fora);
  }, []);

  if (rotuloSelecionada != null) {
    return (
      <div className={`${className} flex items-center justify-between gap-2`}>
        <span className="truncate" title={rotuloSelecionada}>{rotuloSelecionada}</span>
        <button type="button" onClick={() => onEscolher(null)} aria-label="Remover filtro de disciplina"
          className="rotulo shrink-0 text-[11px] font-semibold hover:underline">× tirar</button>
      </div>
    );
  }

  const visiveis = texto.trim().length >= 2 ? opcoes : [];
  const escolher = (op: OpcaoDisciplina) => { onEscolher(op); setTexto(""); setOpcoes([]); setAberta(false); };

  return (
    <div ref={caixa} className="relative">
      <input
        type="search"
        role="combobox"
        aria-expanded={aberta && visiveis.length > 0}
        aria-controls={idLista}
        aria-autocomplete="list"
        aria-activedescendant={ativa >= 0 ? `${idLista}-${ativa}` : undefined}
        value={texto}
        placeholder="ex.: cálculo ou DIM0101"
        className={className}
        onChange={(e) => { setTexto(e.target.value); setAberta(true); }}
        onFocus={() => setAberta(true)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setAtiva((i) => Math.min(i + 1, visiveis.length - 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setAtiva((i) => Math.max(i - 1, 0)); }
          else if (e.key === "Enter" && ativa >= 0 && visiveis[ativa]) { e.preventDefault(); escolher(visiveis[ativa]); }
          else if (e.key === "Escape") setAberta(false);
        }}
      />
      {aberta && texto.trim().length >= 2 && (
        <ul id={idLista} role="listbox"
          className="moldura absolute top-full right-0 left-0 z-20 mt-2 max-h-72 overflow-y-auto bg-surface py-1 text-[14px]">
          {estado === "buscando" && visiveis.length === 0 && <li className="maquina px-3 py-2 text-ink-2">Procurando…</li>}
          {estado === "erro" && <li className="px-3 py-2 text-stamp">A API não respondeu. Tente de novo em instantes.</li>}
          {estado === "" && visiveis.length === 0 && <li className="px-3 py-2 italic text-ink-2">Nenhuma disciplina encontrada.</li>}
          {visiveis.map((op, i) => (
            <li key={op.id} id={`${idLista}-${i}`} role="option" aria-selected={i === ativa}
              onMouseDown={(e) => { e.preventDefault(); escolher(op); }}
              className={`cursor-pointer px-3 py-2 ${i === ativa ? "bg-surface-2" : "hover:bg-surface-2"}`}>
              {op.codigo && <span className="maquina mr-2 text-[12px] font-bold">{op.codigo}</span>}
              {op.nome}
              <span className="maquina ml-2 text-[11px] text-ink-2">{op.docentes} docente{op.docentes === 1 ? "" : "s"}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
