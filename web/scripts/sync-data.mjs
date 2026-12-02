// Prepara public/data para o site.
//  1. Se houver saída do ETL (data/curated/<fonte>/ciclo_<mais recente>/web), copia ela.
//  2. Senão (ex.: build no Render, onde data/ não está no Git), gera os mesmos arquivos a partir
//     de api/dados/ranking_publico.json.gz, o ranking público versionado que a API também serve.
// Uso: node scripts/sync-data.mjs            -> fonte "real" (cai para "simulada", depois para a API)
//      FONTE=simulada node scripts/sync-data.mjs
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { gunzipSync } from "node:zlib";

const raizProjeto = resolve(import.meta.dirname, "..", "..");
const raiz = join(raizProjeto, "data", "curated");
const destino = resolve(import.meta.dirname, "..", "public", "data");
const rankingApi = join(raizProjeto, "api", "dados", "ranking_publico.json.gz");

function cicloMaisRecente(fonte) {
  const dir = join(raiz, fonte);
  if (!existsSync(dir)) return null;
  const ciclos = readdirSync(dir).filter((d) => d.startsWith("ciclo_")).sort();
  const ultimo = ciclos.at(-1);
  return ultimo && existsSync(join(dir, ultimo, "web")) ? join(dir, ultimo, "web") : null;
}

function gerarDoRankingPublico() {
  const { metadados, docentes } = JSON.parse(gunzipSync(readFileSync(rankingApi)).toString("utf-8"));
  mkdirSync(join(destino, "docentes"), { recursive: true });
  const resumo = docentes.map((d) => {
    const copia = { ...d };
    delete copia.componentes; // a decomposição fica só no arquivo de cada docente
    return copia;
  });
  writeFileSync(join(destino, "ranking_resumo.json"), JSON.stringify({ metadados, docentes: resumo }));
  for (const d of docentes) writeFileSync(join(destino, "docentes", `${d.siape}.json`), JSON.stringify(d));
  console.log(`Dados gerados de ${rankingApi} (${docentes.length} docentes)`);
}

const pedida = process.env.FONTE ?? "real";
const origem = cicloMaisRecente(pedida) ?? (pedida === "real" ? cicloMaisRecente("simulada") : null);
rmSync(destino, { recursive: true, force: true });
if (origem) {
  cpSync(origem, destino, { recursive: true });
  console.log(`Dados copiados de ${origem}`);
} else if (existsSync(rankingApi)) {
  gerarDoRankingPublico();
} else {
  console.error(`Nenhuma saída do ETL em ${raiz} nem ${rankingApi}. Rode: python -m ranking_etl.pipeline`);
  process.exit(1);
}
