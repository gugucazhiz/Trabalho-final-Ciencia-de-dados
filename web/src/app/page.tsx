import Link from "next/link";
import { SeloEstudantes, Templo } from "@/components/Gravuras";
import { RankingApp } from "@/components/RankingApp";
import { carregarResumoBuild } from "@/lib/dadosBuild";
import { fmtInt } from "@/lib/ranking";

export default async function Home() {
  const { docentes } = await carregarResumoBuild();
  return (
    <div className="grid gap-10">
      <section aria-labelledby="manchete" className="grid gap-3 text-center">
        <h1 id="manchete" className="titulo text-[clamp(1.6rem,4vw,2.4rem)] leading-tight font-black uppercase">
          Nenhuma nota sem explicação
        </h1>
        <p className="text-sm italic">“Cada nota abre a fórmula inteira”, prometem os estudantes que fazem o ranking.</p>
        <figure className="m-0 mt-2">
          <div className="border border-hair bg-surface px-2 pt-3">
            <Templo className="mx-auto block h-auto w-full max-w-4xl" />
          </div>
          <figcaption className="mt-2 text-xs italic">
            Fig. 1 — Em vez de um veredito, o caminho até a nota. <strong className="not-italic">Gravura da redação.</strong>
          </figcaption>
        </figure>
      </section>

      <section aria-label="Apresentação" className="grid gap-8 border-b border-hair pb-10 md:grid-cols-[1fr_1fr_0.95fr] md:gap-0">
        <div className="md:pr-6">
          <h2 className="versalete text-3xl leading-tight font-black">Bem-vindo ao ranking</h2>
          <p className="capitular mt-3 text-[15px] leading-relaxed">
            <span className="abertura">Uma nota de 0 a 100</span> e de 1 a 5 estrelas para {fmtInt(docentes.length)} docentes,
            calculada só com dados públicos.
          </p>
          <h3 className="mt-4 text-sm font-semibold italic">Como ler esta edição</h3>
          <p className="mt-1 text-[15px] leading-relaxed">
            Procure o seu nome, abra o cartão e confira a conta, indicador por indicador. Dimensão que não se aplica
            aparece como <em>n/a</em>, nunca como zero.
          </p>
        </div>

        <div className="grid content-start gap-4 border-hair md:border-l md:border-dashed md:px-6">
          <p className="capitular text-[15px] leading-relaxed">
            <span className="abertura">A conta fica à vista.</span> Pesos, valores brutos, a faixa do grupo de comparação e o
            que ficou de fora, tudo na mesma tela.
          </p>
          <p className="capitular text-[15px] leading-relaxed">
            <span className="abertura">Nada de veredito.</span> O ranking existe para transparência e auditoria, não para
            competição.
          </p>
          <div className="grid grid-cols-[1fr_auto] items-center gap-3">
            <div className="text-center text-sm leading-relaxed">
              <p className="font-semibold italic">Quem faz</p>
              <p>Estudantes de graduação da UFRN, para a comunidade universitária. Correções são bem-vindas.</p>
            </div>
            <SeloEstudantes tamanho={92} className="text-ouro" />
          </div>
        </div>

        <aside className="md:pl-6" aria-labelledby="auditar">
          <div className="border border-dashed border-hair p-1.5">
            <div className="border border-hair px-5 py-5 text-center">
              <h2 id="auditar" className="titulo text-xl leading-tight font-bold">Para auditar a sua nota</h2>
              <p className="rotulo mt-2 text-[11px] leading-relaxed">Pesos · indicadores<br />faixas · contexto</p>
              <p className="mt-3 text-[15px] leading-relaxed font-semibold italic">
                “Toda nota tem um botão: como essa nota foi calculada. Clique e confira a conta.”
              </p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                <Link href="/metodologia/" className="bg-ink px-3.5 py-2 text-sm text-ouro-tinta hover:opacity-90">Como calculamos</Link>
                <Link href="/metodologia/#fontes" className="bg-ink px-3.5 py-2 text-sm text-ouro-tinta hover:opacity-90">Fontes</Link>
              </div>
            </div>
          </div>
        </aside>
      </section>

      <RankingApp />
    </div>
  );
}
