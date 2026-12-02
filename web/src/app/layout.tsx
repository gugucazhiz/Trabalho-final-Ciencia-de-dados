import type { Metadata, Viewport } from "next";
import { Courier_Prime, Oswald, Playfair_Display, Playfair_Display_SC, Source_Serif_4 } from "next/font/google";
import Link from "next/link";
import { Capelo, FaixaGravura, Livro, Pena } from "@/components/Gravuras";
import { Navegacao } from "@/components/Navegacao";
import { carregarResumoBuild, dataPorExtenso } from "@/lib/dadosBuild";
import "./globals.css";

const titulo = Playfair_Display({ subsets: ["latin"], weight: ["700", "900"], variable: "--font-titulo", display: "swap" });
const tituloSC = Playfair_Display_SC({ subsets: ["latin"], weight: ["700", "900"], variable: "--font-titulo-sc", display: "swap" });
const texto = Source_Serif_4({ subsets: ["latin"], style: ["normal", "italic"], variable: "--font-texto", display: "swap" });
const condensada = Oswald({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--font-condensada", display: "swap" });
const maquina = Courier_Prime({ subsets: ["latin"], weight: ["400", "700"], variable: "--font-maquina", display: "swap" });

export const metadata: Metadata = {
  title: {
    default: "Gazeta dos Docentes · Ranking dos Docentes da UFRN",
    template: "%s · Gazeta dos Docentes",
  },
  description:
    "Ranking transparente e auditável dos docentes da UFRN em ensino, pesquisa, extensão e transparência, calculado a partir de dados abertos oficiais. Feito por estudantes, para estudantes.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#e9dfc6" },
    { media: "(prefers-color-scheme: dark)", color: "#1b1813" },
  ],
};

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const { metadados: m } = await carregarResumoBuild();
  const fontes = [titulo, tituloSC, texto, condensada, maquina].map((f) => f.variable).join(" ");
  return (
    <html lang="pt-BR" className={`h-full antialiased ${fontes}`}>
      <body className="flex min-h-full flex-col">
        <a href="#conteudo" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-surface focus:px-3 focus:py-2">
          Pular para o conteúdo
        </a>

        <header className="mx-auto w-full max-w-6xl px-4 pt-6 text-center">
          <p className="rotulo inline-flex items-center gap-2 text-sm font-semibold tracking-[0.14em]">
            <Capelo width={22} height={22} className="text-ouro" /> Por estudantes, para estudantes
          </p>
          <Link href="/" className="block">
            <p className="versalete mt-1 text-[clamp(2.6rem,9vw,5.6rem)] leading-[0.95] font-black text-stamp">
              Gazeta dos Docentes
            </p>
          </Link>
          <p className="versalete mt-3 text-[clamp(0.72rem,1.6vw,0.95rem)] font-bold tracking-[0.08em] uppercase">
            Ranking dos docentes da UFRN · notas, indicadores e contas abertas ao público
          </p>
          <p className="maquina mt-2 text-xs leading-relaxed uppercase">
            Vol. I, N.º 1 · {m.ciclo.replace("Ranking ", "Ciclo ")} · Natal, RN
            <br />
            {dataPorExtenso(m.gerado_em)}
          </p>
          <div className="mt-4">
            <Navegacao />
          </div>
        </header>

        <div className="mx-auto mt-5 w-full max-w-3xl px-4">
          <p className="moldura bg-surface/40 px-5 py-2.5 text-center text-sm leading-relaxed">
            <strong className="rotulo mr-1 font-semibold">Aviso ao leitor ·</strong>
            Projeto independente, sem vínculo oficial com a UFRN. A nota é um retrato de dados públicos e{" "}
            <strong>não é uma avaliação de mérito</strong>.{" "}
            <Link href="/metodologia/" className="sublinhado">Entenda o método</Link>.
          </p>
        </div>

        <main id="conteudo" className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
          {m.fonte === "simulada" && (
            <p className="carimbo rotulo mx-auto mb-6 w-fit px-3 py-1 text-sm font-semibold">Dados simulados</p>
          )}
          {children}
        </main>

        <footer className="mt-8">
          <div className="text-ink">
            <FaixaGravura className="mx-auto block h-14 w-full max-w-6xl" />
          </div>
          <div className="bg-ink text-papel">
            <div className="mx-auto max-w-6xl px-4 py-6">
              <div className="grid items-center gap-4 border border-papel/70 px-5 py-4 outline outline-1 outline-offset-[3px] outline-papel/70 sm:grid-cols-[auto_1fr_auto]">
                <p className="versalete text-xl font-black">Gazeta dos Docentes</p>
                <p className="text-center text-sm italic leading-relaxed">
                  Feito por estudantes, para estudantes universitários. Sem vínculo oficial com a UFRN; não é avaliação de mérito.
                  <br />
                  Fontes: <a className="sublinhado" href="https://dados.ufrn.br">dados.ufrn.br</a> e abas públicas do SIGAA ·{" "}
                  metodologia v{m.metodologia.versao} ·{" "}
                  <a className="sublinhado" href="https://ranking-docentes-ufrn-api.onrender.com/docs">API pública</a>
                </p>
                <div className="flex justify-center gap-3">
                  <Capelo width={26} height={26} /><Livro width={26} height={26} /><Pena width={26} height={26} />
                </div>
              </div>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
