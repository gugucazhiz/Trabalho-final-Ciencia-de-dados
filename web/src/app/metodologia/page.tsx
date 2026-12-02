import type { Metadata } from "next";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { CLASSE_COR } from "@/components/BarrasDimensao";
import { fmt1, fmtInt, NOME_DIMENSAO, CODIGO_DIMENSAO } from "@/lib/ranking";
import { DIMENSOES, type Resumo } from "@/lib/tipos";

export const metadata: Metadata = { title: "Como calculamos" };

const PCT = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });
const PESO = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// Mesmos nomes das etiquetas dos cartões e do filtro (lib/ranking.ts::SITUACOES).
const SITUACOES_DESCRITAS = [
  {
    chave: "flag_cargo_gestao", nome: "Direção/chefia",
    oque: "Exercício de cargo de direção ou chefia: reitoria e vice-reitoria, pró-reitoria, direção (de centro, unidade ou órgão), chefia de departamento, setor ou gabinete, superintendência, secretaria, corregedoria, ouvidoria ou auditoria.",
    como: "Designação titular de cargo de direção (CD), função gratificada (FG) ou função comissionada (FC) com uma dessas atividades, somando 180 dias ou mais dentro da janela. Coordenação de curso ou de pós-graduação, assessoria e substituição eventual (FSR) não contam.",
    efeito: "",
  },
  {
    chave: "flag_licenca_prolongada", nome: "Licença",
    oque: "Licença gestante, adotante, paternidade ou para tratamento de saúde (própria ou de familiar).",
    como: "Licença registrada que cobre pelo menos metade de algum semestre da janela.",
    efeito: "os semestres de licença saem da divisão da carga didática, então a carga por semestre é calculada só sobre os semestres em que o docente estava disponível. Licenciado a janela inteira: Ensino não se aplica, e o peso dessa dimensão é redistribuído.",
  },
  {
    chave: "flag_afastado_capacitacao", nome: "Afastamento p/ capacitação",
    oque: "Afastamento para mestrado, doutorado, pós-doutorado, licença capacitação ou estudo/missão no exterior.",
    como: "Afastamento registrado que cobre pelo menos metade de algum semestre da janela.",
    efeito: "o mesmo da licença: os semestres afastados não contam na divisão da carga didática, e quem esteve afastado a janela inteira fica com Ensino não se aplica.",
  },
  {
    chave: "flag_ingresso_recente", nome: "Ingresso recente",
    oque: "Docente admitido nos 2 anos anteriores ao fim da janela.",
    como: "Data de admissão no cadastro de docentes.",
    efeito: "nenhum ajuste automático. A etiqueta só avisa que o histórico ainda é curto, então projetos, orientações e ações tendem a ser menos numerosos.",
  },
  {
    chave: "flag_cedido", nome: "Cedido (fora do ranking)",
    oque: "Servidor que a UFRN emprestou a outro órgão público: cessão à EBSERH (hospitais universitários), a ministério, outra universidade ou governo, requisição, ou mandato eletivo ou classista. Continua no quadro, mas trabalha em outro lugar.",
    como: "Vínculo \"Cedido\" no cadastro de docentes, ou cessão, requisição ou mandato registrado e ainda vigente no fim da janela.",
    efeito: "fica fora da ordenação, sem posição e sem estrelas, porque enquanto está cedido não dá aula, não orienta e não faz extensão pela UFRN. As notas continuam calculadas e aparecem na busca por nome ou no filtro de etiqueta.",
  },
] as const;

type Qualidade = {
  universo?: { docentes_cadastro?: number; docentes_quadro?: number; elegiveis?: number; flags?: Record<string, number> };
  ensino?: { taxa_vinculo_avaliacoes?: number };
  pesquisa?: { taxa_vinculo_ic?: number };
  extensao?: { taxa_vinculo_extensao?: number; coordenadores_distintos_nao_docentes?: number };
  digital?: { perfis_digitais_coletados?: number };
};

async function carregarMetadados() {
  // Lido no build (site estático): os mesmos metadados que acompanham os dados do ciclo.
  const bruto = await readFile(join(process.cwd(), "public", "data", "ranking_resumo.json"), "utf-8");
  return (JSON.parse(bruto) as Resumo).metadados;
}

export default async function Metodologia() {
  const m = await carregarMetadados();
  const q = m.qualidade as Qualidade;
  const pesos = m.metodologia.pesos;

  return (
    <article className="mx-auto grid max-w-3xl gap-8 text-[15px] leading-relaxed">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">Como calculamos</h1>
        <p className="mt-2 text-ink-2">
          Metodologia v{m.metodologia.versao} · {m.ciclo} · semestres {m.periodos[0]} a {m.periodos.at(-1)}.
          Todo número publicado pode ser refeito a partir dos dados abertos e do código do projeto.
        </p>
      </header>

      <section className="grid gap-3">
        <h2 className="text-lg font-semibold">A fórmula</h2>
        <p className="rounded-lg bg-surface p-4 font-mono text-sm">
          Score = {DIMENSOES.map((d, i) => (
            <span key={d}>{i > 0 && " + "}{PESO.format(pesos[d.toUpperCase() as keyof typeof pesos])} × N<sub>{NOME_DIMENSAO[d]}</sub></span>
          ))}
        </p>
        <div className="flex h-7 w-full gap-[2px]" role="img"
          aria-label={DIMENSOES.map((d) => `${NOME_DIMENSAO[d]} ${PCT.format(pesos[d.toUpperCase() as keyof typeof pesos])}`).join(", ")}>
          {DIMENSOES.map((d) => {
            const p = pesos[d.toUpperCase() as keyof typeof pesos];
            return (
              <div key={d} className={`flex items-center rounded px-2 ${CLASSE_COR[d]}`} style={{ width: `${p * 100}%` }}>
                <span className={`text-xs font-semibold ${d === "digital" ? "text-[#0b0b0b]" : "text-white"}`}>{PCT.format(p)}</span>
              </div>
            );
          })}
        </div>
        <ul className="flex flex-wrap gap-x-4 text-xs text-ink-2">
          {DIMENSOES.map((d) => (
            <li key={d} className="inline-flex items-center gap-1.5">
              <span className={`inline-block h-2.5 w-2.5 rounded-sm ${CLASSE_COR[d]}`} aria-hidden />{NOME_DIMENSAO[d]}
            </li>
          ))}
        </ul>
        <p>
          Cada N vai de 0 a 100 e é a média ponderada dos indicadores da dimensão, já normalizados. Uma dimensão sem dado
          aplicável (por exemplo, Ensino de quem esteve afastado a janela inteira) <strong>não vira zero</strong>: ela sai
          da conta e o peso dela é redistribuído entre as demais. Quem exerceu direção ou chefia recebe, em
          seguida, +{fmtInt(m.metodologia.bonus_gestao)} pontos nesse score (teto 100).
        </p>
      </section>

      <section className="grid gap-3">
        <h2 className="text-lg font-semibold">Indicadores</h2>
        <div className="overflow-x-auto rounded-lg border border-hair bg-surface">
          <table className="w-full min-w-[36rem] text-sm">
            <thead className="text-left text-xs text-ink-2">
              <tr className="border-b border-hair">
                <th className="px-3 py-2 font-medium">Dimensão</th>
                <th className="px-3 py-2 font-medium">Indicador</th>
                <th className="px-3 py-2 text-right font-medium">Peso</th>
                <th className="px-3 py-2 font-medium">Fonte</th>
              </tr>
            </thead>
            <tbody>
              {m.indicadores.map((i) => {
                const d = CODIGO_DIMENSAO[i.dimensao];
                return (
                  <tr key={i.codigo} className="border-b border-hair align-top last:border-0">
                    <td className="px-3 py-2 whitespace-nowrap">
                      <span className={`mr-2 inline-block h-2.5 w-2.5 rounded-sm ${CLASSE_COR[d]}`} aria-hidden />{NOME_DIMENSAO[d]}
                    </td>
                    <td className="px-3 py-2">
                      <div className="font-medium">{i.nome}</div>
                      <div className="text-xs text-ink-2">{i.descricao}</div>
                    </td>
                    <td className="num px-3 py-2 text-right">{PCT.format(i.peso_na_dimensao)}</td>
                    <td className="px-3 py-2 text-xs text-ink-2">{i.dataset_fonte}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      <section className="grid gap-2">
        <h2 className="text-lg font-semibold">Tratamento estatístico</h2>
        <ol className="grid list-decimal gap-2 pl-5">
          <li>
            <strong>Amortecimento bayesiano da avaliação discente.</strong> Cada turma vale
            (n × média + k × μ) / (n + k), com k = {fmtInt(m.metodologia.k_prior)} e μ = média do departamento no semestre.
            Uma turma de 2 alunos com média 10 mal mexe na nota, e uma turma de 40 mexe bastante. O portal não publica quantos
            alunos responderam, por isso n é o tamanho da turma.
          </li>
          <li>
            <strong>Contagens em escala log(1 + x)</strong>: os primeiros projetos ou orientações pesam mais do que os
            últimos de quem já tem muitos.
          </li>
          <li>
            <strong>Normalização Min-Max dentro do departamento</strong>, para não comparar áreas com culturas de produção
            diferentes. A régua vai do percentil {PCT.format(m.metodologia.winsor[0])} (vale 0) ao
            percentil {PCT.format(m.metodologia.winsor[1])} (vale 100), para que um único caso extremo não achate os
            colegas. Departamentos com menos de {m.metodologia.min_docentes_grupo} docentes usam o centro como referência.
          </li>
          <li>
            <strong>Indicador não observado</strong>: se ninguém do grupo tem o dado (o dataset não cobre aquela unidade),
            o indicador é desconsiderado em vez de virar zero.
          </li>
        </ol>
      </section>

      <section className="grid gap-2">
        <h2 id="situacoes" className="text-lg font-semibold">Situações funcionais</h2>
        <p>
          Algumas situações da carreira mudam o que é justo cobrar de um docente. Elas aparecem como etiquetas nos
          cartões e podem ser usadas como filtro. A fonte é sempre o portal de dados abertos:{" "}
          <code>ausencias</code> (afastamentos, licenças e cessões), <code>funcoes</code> (cargos e funções) e{" "}
          <code>docentes</code> (vínculo e admissão).
        </p>
        <dl className="grid gap-3">
          {SITUACOES_DESCRITAS.map((s) => (
            <div key={s.chave} className="rounded-lg border border-hair bg-surface p-4">
              <dt className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="font-semibold">{s.nome}</span>
                {q.universo?.flags?.[s.chave] != null && (
                  <span className="text-xs text-ink-2">{fmtInt(q.universo.flags[s.chave])} docentes neste ciclo</span>
                )}
              </dt>
              <dd className="mt-2 grid gap-1.5 text-sm">
                <p><strong>O que é:</strong> {s.oque}</p>
                <p><strong>Como identificamos:</strong> {s.como}</p>
                <p>
                  <strong>Efeito na nota:</strong>{" "}
                  {s.chave === "flag_cargo_gestao"
                    ? <>a carga didática não é cobrada (sem nenhuma turma, Ensino não se aplica) e o score recebe <strong>+{fmtInt(m.metodologia.bonus_gestao)} pontos</strong>, com teto de 100.</>
                    : s.efeito}
                </p>
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="grid gap-3">
        <h2 className="text-lg font-semibold">Estrelas e selos</h2>
        <ul className="grid gap-1 text-sm">
          {m.faixas.map((f) => (
            <li key={f.estrelas} className="num">
              {"★".repeat(f.estrelas)}<span className="text-axis">{"★".repeat(5 - f.estrelas)}</span>
              {" "}{fmt1(f.score_min)} a {fmt1(Math.min(f.score_max, 100))} · {f.rotulo}
            </li>
          ))}
        </ul>
        <dl className="grid gap-2 text-sm sm:grid-cols-2">
          {m.selos.map((s) => (
            <div key={s.codigo} className="rounded-lg border border-hair bg-surface p-3">
              <dt className="font-medium">{s.nome}</dt>
              <dd className="text-xs text-ink-2">{s.criterio}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="grid gap-2">
        <h2 className="text-lg font-semibold">Quem é quem: ligação entre os dados</h2>
        <p>
          Cada dataset identifica o docente de um jeito: SIAPE, um código interno do SIGAA, um código de servidor
          ou só o nome. As ligações são feitas por pontes confirmadas (a turma avaliada, por exemplo), e nunca só por um nome
          que tenha homônimo. Quando a ligação automática não basta, conferimos a página pública de cada candidato no SIGAA: se as ações, projetos ou turmas pendentes aparecem lá, o vínculo está confirmado pelo próprio sistema. Na dúvida, o registro fica em quarentena para revisão humana e não soma pontos.
        </p>
        {q.universo && (
          <dl className="grid grid-cols-2 gap-3 rounded-lg border border-hair bg-surface p-4 text-sm sm:grid-cols-4">
            <div><dt className="text-xs text-ink-2">Docentes do quadro</dt><dd className="text-lg font-semibold">{fmtInt(q.universo.docentes_quadro)}</dd></div>
            <div><dt className="text-xs text-ink-2">Avaliações vinculadas</dt><dd className="text-lg font-semibold">{q.ensino?.taxa_vinculo_avaliacoes != null ? PCT.format(q.ensino.taxa_vinculo_avaliacoes) : "—"}</dd></div>
            <div><dt className="text-xs text-ink-2">Orientações de IC vinculadas</dt><dd className="text-lg font-semibold">{q.pesquisa?.taxa_vinculo_ic != null ? PCT.format(q.pesquisa.taxa_vinculo_ic) : "—"}</dd></div>
            <div><dt className="text-xs text-ink-2">Ações de extensão vinculadas</dt><dd className="text-lg font-semibold">{q.extensao?.taxa_vinculo_extensao != null ? PCT.format(q.extensao.taxa_vinculo_extensao) : "—"}</dd></div>
          </dl>
        )}
        <p className="text-xs text-ink-2">
          Avaliações sem vínculo são, em sua maioria, de ex-docentes, aposentados e substitutos, que estão fora do ranking. Na
          extensão, parte das ações é coordenada por servidores técnicos.
        </p>
      </section>

      <section className="grid gap-2">
        <h2 className="text-lg font-semibold">Limitações</h2>
        <ul className="grid list-disc gap-1.5 pl-5">
          <li>O ranking mede só o que está em dados abertos. Publicações e orientações de pós-graduação têm dados no portal apenas até 2020 e não entram.</li>
          <li>A pesquisa usa a contagem atual de projetos por pesquisador, porque o portal não publica o coordenador de cada projeto.</li>
          <li>A extensão credita só o coordenador. Membros de equipe não aparecem nos dados.</li>
          <li>Parte da docência do ensino básico (NEI, escolas) pode não estar no dataset de turmas.</li>
          <li>As notas são relativas ao departamento e mudam quando colegas entram ou saem.</li>
        </ul>
      </section>

      <section className="grid gap-2">
        <h2 className="text-lg font-semibold">Privacidade</h2>
        <p>
          São usados apenas dados funcionais que a UFRN já publica. A página pública do SIGAA traz o currículo Lattes
          completo, mas só guardamos quais campos estão preenchidos, o link e a data de atualização do Lattes, e links que o
          próprio docente declarou. Não são usados dados de redes sociais nem contagens de seguidores.
        </p>
      </section>
    </article>
  );
}
