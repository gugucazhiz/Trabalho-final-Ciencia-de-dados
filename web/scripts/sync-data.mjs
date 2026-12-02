// Copia a saída web do ETL (data/curated/<fonte>/ciclo_<mais recente>/web) para public/data.
// Uso: node scripts/sync-data.mjs            -> fonte "real" (cai para "simulada" se não houver)
//      FONTE=simulada node scripts/sync-data.mjs
import { cpSync, existsSync, readdirSync, rmSync } from "node:fs";
import { join, resolve } from "node:path";

const raiz = resolve(import.meta.dirname, "..", "..", "data", "curated");
const destino = resolve(import.meta.dirname, "..", "public", "data");

function cicloMaisRecente(fonte) {
  const dir = join(raiz, fonte);
  if (!existsSync(dir)) return null;
  const ciclos = readdirSync(dir).filter((d) => d.startsWith("ciclo_")).sort();
  const ultimo = ciclos.at(-1);
  return ultimo && existsSync(join(dir, ultimo, "web")) ? join(dir, ultimo, "web") : null;
}

const pedida = process.env.FONTE ?? "real";
const origem = cicloMaisRecente(pedida) ?? (pedida === "real" ? cicloMaisRecente("simulada") : null);
if (!origem) {
  console.error(`Nenhuma saída do ETL encontrada em ${raiz}. Rode: python -m ranking_etl.pipeline`);
  process.exit(1);
}
rmSync(destino, { recursive: true, force: true });
cpSync(origem, destino, { recursive: true });
console.log(`Dados copiados de ${origem}`);
