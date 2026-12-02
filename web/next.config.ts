import type { NextConfig } from "next";

// Site 100% estático: os dados vêm de public/data (gerados pelo ETL) e o
// resultado de `next build` (pasta out/) pode ser servido por qualquer host.
const nextConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  images: { unoptimized: true },
  turbopack: {
    root: process.cwd(), // evita que um package-lock.json da pasta do usuário vire a raiz
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
