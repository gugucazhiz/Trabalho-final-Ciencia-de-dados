// Cliente da API pública para os relatos de aprovação (o ranking em si vem dos JSON estáticos).
import type { Agregado, Disciplina, DisciplinasDoDocente, OpcaoDisciplina, Resultado } from "./tipos.ts";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "https://ranking-docentes-ufrn-api.onrender.com").replace(/\/$/, "");

const CHAVE_DISPOSITIVO = "gazeta.dispositivo";

/** UUID anônimo deste navegador: só serve para cada um poder trocar ou apagar o próprio relato. */
export function idDispositivo(): string {
  let id = localStorage.getItem(CHAVE_DISPOSITIVO);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(CHAVE_DISPOSITIVO, id);
  }
  return id;
}

async function pedir<T>(caminho: string, init?: RequestInit): Promise<T> {
  const r = await fetch(`${API_URL}${caminho}`, init);
  if (!r.ok) {
    let msg = `HTTP ${r.status}`;
    try {
      const corpo = await r.json();
      if (typeof corpo?.detail === "string") msg = corpo.detail;
    } catch { /* corpo não é JSON */ }
    throw new Error(msg);
  }
  return r.json() as Promise<T>;
}

export function resumoRelatos(signal?: AbortSignal) {
  return pedir<{ por_docente: Record<string, Agregado> }>("/relatos/resumo", { signal }).then((r) => r.por_docente);
}

export function disciplinasDoDocente(siape: string, signal?: AbortSignal) {
  return pedir<DisciplinasDoDocente>(`/docentes/${siape}/disciplinas`, { signal, headers: { "X-Dispositivo": idDispositivo() } });
}

export function enviarRelato(siape: string, idComponente: string, resultado: Resultado) {
  return pedir<DisciplinasDoDocente>(`/docentes/${siape}/disciplinas/${encodeURIComponent(idComponente)}/relato`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", "X-Dispositivo": idDispositivo() },
    body: JSON.stringify({ resultado }),
  });
}

export function apagarRelato(siape: string, idComponente: string) {
  return pedir<DisciplinasDoDocente>(`/docentes/${siape}/disciplinas/${encodeURIComponent(idComponente)}/relato`, {
    method: "DELETE",
    headers: { "X-Dispositivo": idDispositivo() },
  });
}

export function buscarDisciplinas(q: string, signal?: AbortSignal) {
  return pedir<OpcaoDisciplina[]>(`/disciplinas?q=${encodeURIComponent(q)}&limit=15`, { signal });
}

export function obterDisciplina(id: string, signal?: AbortSignal) {
  return pedir<Pick<Disciplina, "id" | "codigo" | "nome"> & { siapes: string[] }>(`/disciplinas/${encodeURIComponent(id)}`, { signal });
}
