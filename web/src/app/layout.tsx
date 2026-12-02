import type { Metadata, Viewport } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Ranking dos Docentes · UFRN (dados abertos)",
    template: "%s · Ranking dos Docentes · UFRN",
  },
  description:
    "Ranking transparente e auditável dos docentes da UFRN em ensino, pesquisa, extensão e transparência, calculado a partir de dados abertos oficiais.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f6f6f4" },
    { media: "(prefers-color-scheme: dark)", color: "#0b0b0b" },
  ],
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR" className="h-full antialiased">
      <body className="flex min-h-full flex-col">
        <a href="#conteudo" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded focus:bg-surface focus:px-3 focus:py-2">
          Pular para o conteúdo
        </a>
        <header className="border-b border-hair bg-surface">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
            <Link href="/" className="flex items-baseline gap-2">
              <span className="text-lg font-semibold tracking-tight">Ranking dos Docentes</span>
              <span className="text-sm text-ink-2">UFRN · dados abertos</span>
            </Link>
            <nav aria-label="Principal" className="flex gap-1 text-sm">
              <Link href="/" className="rounded-md px-3 py-1.5 hover:bg-plane">Ranking</Link>
              <Link href="/metodologia/" className="rounded-md px-3 py-1.5 hover:bg-plane">Como calculamos</Link>
            </nav>
          </div>
        </header>
        <div className="bg-notice text-notice-ink">
          <p className="mx-auto max-w-6xl px-4 py-2 text-xs leading-relaxed">
            Projeto independente, sem vínculo oficial com a UFRN. As notas resumem só o que está registrado
            em dados abertos e são relativas ao próprio departamento. Não são uma avaliação de mérito.
          </p>
        </div>
        <main id="conteudo" className="mx-auto w-full max-w-6xl flex-1 px-4 py-6">
          {children}
        </main>
        <footer className="border-t border-hair bg-surface">
          <div className="mx-auto max-w-6xl px-4 py-4 text-xs text-ink-2">
            Fontes: <a className="text-link underline" href="https://dados.ufrn.br">dados.ufrn.br</a> e páginas
            públicas do SIGAA. Metodologia aberta, com código e decomposição de cada nota publicados.
          </div>
        </footer>
      </body>
    </html>
  );
}
