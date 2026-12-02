# Web — Ranking dos Docentes da UFRN

Aplicação Next.js 16 + Tailwind 4, exportada como **site estático** (`out/`), que pode ser hospedada em qualquer servidor de arquivos (Netlify, GitHub Pages, Nginx).

## Uso

```bash
npm install
npm run dev        # copia os dados do ETL para public/data e sobe em http://localhost:3000
npm run build      # gera out/ (site estático)
npm test           # testes da lógica de filtro/ordenação (node --test)
```

`npm run sync-data` copia `../data/curated/<fonte>/ciclo_<mais recente>/web/` para `public/data/`. Por padrão usa a fonte `real` e, se ela não existir, a `simulada`. Para forçar a fonte simulada: `FONTE=simulada npm run sync-data`.

## O que tem

| Tela | Conteúdo |
|---|---|
| `/` | Resumo da seleção (total, mediana, % com 4–5 estrelas, distribuição clicável por estrelas); filtros por busca (nome/SIAPE, sem acento), centro, departamento, selo e ordenação por score ou por dimensão; cartões com posição, estrelas, medidores das 4 dimensões, selos e situações consideradas |
| Modal "Como essa nota foi calculada" | Composição do score por dimensão (barra + tabela), pesos redistribuídos, cada indicador com valor, régua do grupo (p5 → p95), nota normalizada e pontos, observações do ETL e contexto (janela, turmas, afastamentos) |
| `/metodologia` | Gerada no build a partir dos metadados do ciclo: fórmula, indicadores, tratamento estatístico, exceções, faixas, selos, taxas de vínculo, limitações e privacidade |

Os filtros e o docente aberto ficam na URL (`?q=&centro=&unidade=&ordem=&estrelas=&selo=&d=<siape>`), então qualquer visão pode ser compartilhada.

## Dados

- `public/data/ranking_resumo.json`: índice leve, carregado uma vez (cerca de 2,4 MB, ~300 KB com gzip).
- `public/data/docentes/<siape>.json`: decomposição, carregada só quando o modal abre.

## Visualização

As 4 dimensões usam os slots 1–4 de uma paleta categórica validada para daltonismo nos temas claro e escuro. Toda barra tem rótulo de texto, e o modal tem a tabela com os números, então a cor nunca carrega a informação sozinha. As estrelas são desenhadas em tinta de texto, para não se confundir com o amarelo da dimensão Transparência.
