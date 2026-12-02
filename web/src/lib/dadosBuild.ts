// Leitura no build (site estático): os mesmos dados que o navegador baixa de /data.
// Só pode ser importado por componentes de servidor.
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import type { Resumo } from "./tipos";

let cache: Promise<Resumo> | null = null;

export function carregarResumoBuild(): Promise<Resumo> {
  cache ??= readFile(join(process.cwd(), "public", "data", "ranking_resumo.json"), "utf-8").then(
    (bruto) => JSON.parse(bruto) as Resumo,
  );
  return cache;
}

/** "terça-feira, 1 de dezembro de 2026", no fuso de Natal. */
export function dataPorExtenso(iso: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "America/Fortaleza",
  }).format(new Date(iso));
}
