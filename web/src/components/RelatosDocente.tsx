"use client";

import { useEffect, useState } from "react";
import { apagarRelato, disciplinasDoDocente, enviarRelato } from "@/lib/api";
import { fmt1 } from "@/lib/ranking";
import type { Agregado, Disciplina, DisciplinasDoDocente, Resultado } from "@/lib/tipos";

const VISIVEIS = 8;

function rotuloDisciplina(d: Disciplina): string {
  return `${d.codigo ? `${d.codigo} · ` : ""}${d.nome}`;
}

/** Barra aprovados (tinta) × reprovados (carimbo), sempre com os números ao lado. */
function BarraRelatos({ r }: { r: Agregado }) {
  if (!r.total) return <span className="maquina text-[12px] italic text-ink-2">sem relatos</span>;
  const pa = (100 * r.aprovados) / r.total;
  return (
    <span className="grid grid-cols-[1fr_auto] items-center gap-2">
      <span className="trilho flex h-2.5" role="img" aria-label={`${r.aprovados} aprovados e ${r.reprovados} reprovados`}>
        <span className="barra-dado h-full bg-ink" style={{ width: `${pa}%` }} />
        <span className="barra-dado h-full bg-stamp hachura-ensino" style={{ width: `${100 - pa}%` }} />
      </span>
      <span className="maquina num text-[12px] whitespace-nowrap">
        <strong>{fmt1(r.taxa_aprovacao)}%</strong> · {r.aprovados}✓ {r.reprovados}✗
      </span>
    </span>
  );
}

export function RelatosDocente({ siape, onAlterado }: { siape: string; onAlterado: () => void }) {
  const [dados, setDados] = useState<DisciplinasDoDocente | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [escolhida, setEscolhida] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [aviso, setAviso] = useState<{ tipo: "ok" | "erro"; texto: string } | null>(null);
  const [todas, setTodas] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    disciplinasDoDocente(siape, ctrl.signal)
      .then((d) => { setDados(d); setEscolhida((atual) => atual || d.disciplinas[0]?.id || ""); })
      .catch((e: unknown) => { if (!ctrl.signal.aborted) setErro(e instanceof Error ? e.message : String(e)); });
    return () => ctrl.abort();
  }, [siape]);

  const agir = async (acao: () => Promise<DisciplinasDoDocente>, sucesso: string) => {
    setEnviando(true);
    setAviso(null);
    try {
      setDados(await acao());
      setAviso({ tipo: "ok", texto: sucesso });
      onAlterado();
    } catch (e) {
      setAviso({ tipo: "erro", texto: e instanceof Error ? e.message : String(e) });
    } finally {
      setEnviando(false);
    }
  };

  if (erro) {
    return <p className="text-[15px] text-ink-2">Os relatos não puderam ser carregados agora ({erro}). Tente de novo em instantes.</p>;
  }
  if (!dados) {
    return <p className="maquina text-[13px] text-ink-2" aria-busy="true">Buscando os relatos na API (pode levar até um minuto se ela estiver acordando)…</p>;
  }
  if (!dados.disciplinas.length) {
    return <p className="text-[15px] italic text-ink-2">Não há turmas deste docente registradas na janela do ranking, então não há disciplinas para relatar.</p>;
  }

  const atual = dados.disciplinas.find((d) => d.id === escolhida);
  const ordenadas = [...dados.disciplinas].sort((a, b) => b.relatos.total - a.relatos.total);
  const lista = todas ? ordenadas : ordenadas.slice(0, VISIVEIS);
  const g = dados.geral;

  return (
    <div className="grid gap-5">
      <div className="flex flex-wrap items-end gap-x-6 gap-y-2">
        {g.total > 0 ? (
          <>
            <p className="flex items-baseline gap-2">
              <span className="titulo num text-[2.6rem] leading-none font-black">{fmt1(g.taxa_aprovacao)}%</span>
              <span className="maquina text-[13px]">de aprovação relatada</span>
            </p>
            <p className="maquina text-[13px] text-ink-2">
              {g.total} relato{g.total === 1 ? "" : "s"}: {g.aprovados} aprovado{g.aprovados === 1 ? "" : "s"}, {g.reprovados} reprovado{g.reprovados === 1 ? "" : "s"}
            </p>
          </>
        ) : (
          <p className="text-[15px] italic">Nenhum relato ainda. Seja o primeiro a contar como foi.</p>
        )}
      </div>

      {/* ---------- formulário ---------- */}
      <form className="moldura grid gap-3 bg-surface-2/50 p-4" onSubmit={(e) => e.preventDefault()}
        aria-label="Relatar aprovação ou reprovação">
        <label className="grid gap-1.5">
          <span className="rotulo text-[11px]">Você cursou com este docente? Escolha a disciplina</span>
          <select value={escolhida} onChange={(e) => { setEscolhida(e.target.value); setAviso(null); }}
            className="h-10 w-full border border-hair bg-surface px-2.5 text-[15px]">
            {dados.disciplinas.map((d) => (
              <option key={d.id} value={d.id}>{rotuloDisciplina(d)} ({d.periodos.join(", ")})</option>
            ))}
          </select>
        </label>
        {atual?.meu_relato ? (
          <p className="flex flex-wrap items-center gap-3 text-[15px]">
            Seu relato: <strong className={`rotulo text-[13px] ${atual.meu_relato === "REPROVADO" ? "text-stamp" : ""}`}>
              {atual.meu_relato === "APROVADO" ? "aprovado(a)" : "reprovado(a)"}</strong>
            <button type="button" disabled={enviando} className="sublinhado text-[14px] disabled:opacity-50"
              onClick={() => agir(() => apagarRelato(siape, atual.id), "Relato apagado.")}>desfazer</button>
            <button type="button" disabled={enviando} className="sublinhado text-[14px] disabled:opacity-50"
              onClick={() => agir(() => enviarRelato(siape, atual.id, atual.meu_relato === "APROVADO" ? "REPROVADO" : "APROVADO"), "Relato trocado.")}>
              trocar para {atual.meu_relato === "APROVADO" ? "reprovado(a)" : "aprovado(a)"}
            </button>
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {(["APROVADO", "REPROVADO"] as Resultado[]).map((r) => (
              <button key={r} type="button" disabled={enviando || !atual}
                onClick={() => atual && agir(() => enviarRelato(siape, atual.id, r), "Obrigado! Seu relato foi registrado.")}
                className={`rotulo px-4 py-2.5 text-[12px] font-semibold tracking-[0.14em] disabled:opacity-50 ${r === "APROVADO" ? "bg-ink text-ouro-tinta hover:opacity-90" : "carimbo hover:bg-stamp hover:text-surface"}`}>
                {r === "APROVADO" ? "Fui aprovado(a)" : "Fui reprovado(a)"}
              </button>
            ))}
          </div>
        )}
        {aviso && (
          <p role="status" className={`text-[14px] ${aviso.tipo === "erro" ? "text-stamp" : ""}`}>{aviso.texto}</p>
        )}
        <p className="text-[12.5px] italic text-ink-2">
          Anônimo: guardamos só um código aleatório deste navegador, para você poder trocar ou desfazer. Um relato por disciplina.
          Os relatos não são verificados e <strong>não entram na nota</strong>.
        </p>
      </form>

      {/* ---------- por disciplina ---------- */}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[34rem] text-[15px]">
          <caption className="sr-only">Relatos por disciplina</caption>
          <thead>
            <tr className="border-b-2 border-hair text-left">
              <th className="rotulo px-3 py-2 text-[11px] font-semibold">Disciplina</th>
              <th className="rotulo px-3 py-2 text-[11px] font-semibold">Semestres</th>
              <th className="rotulo w-[40%] px-3 py-2 text-[11px] font-semibold">Aprovação relatada</th>
            </tr>
          </thead>
          <tbody>
            {lista.map((d) => (
              <tr key={d.id} className="border-b border-dotted border-ink-2 align-middle">
                <td className="px-3 py-2">
                  {d.codigo && <span className="maquina mr-1.5 text-[12px] font-bold">{d.codigo}</span>}
                  {d.nome}
                  {d.meu_relato && <span className="maquina ml-1.5 text-[11px] text-ink-2">(seu relato)</span>}
                </td>
                <td className="maquina px-3 py-2 text-[12px] text-ink-2">{d.periodos.join(", ")}</td>
                <td className="px-3 py-2"><BarraRelatos r={d.relatos} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {ordenadas.length > VISIVEIS && (
        <button type="button" onClick={() => setTodas((t) => !t)} className="sublinhado justify-self-start text-[14px]">
          {todas ? "Mostrar menos" : `Ver todas as ${ordenadas.length} disciplinas`}
        </button>
      )}
    </div>
  );
}
