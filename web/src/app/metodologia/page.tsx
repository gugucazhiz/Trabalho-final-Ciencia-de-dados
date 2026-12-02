import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Amostra, CLASSE_COR, HACHURA } from "@/components/BarrasDimensao";
import { Ampulheta, Brasao, Compasso, Globo, Livro, Louro, Pergaminho, Vitruviano } from "@/components/Gravuras";
import { carregarResumoBuild } from "@/lib/dadosBuild";
import { fmt1, fmtInt, NOME_DIMENSAO, CODIGO_DIMENSAO } from "@/lib/ranking";
import { DIMENSOES } from "@/lib/tipos";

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

const FONTES: { slug: string; nome: string; uso: string }[] = [
  { slug: "docentes", nome: "Docentes", uso: "Universo, lotação, vínculo e admissão" },
  { slug: "pessoas", nome: "Servidores (pessoas)", uso: "Nomes de todos os servidores, para detectar homônimos" },
  { slug: "unidades", nome: "Unidades", uso: "Hierarquia departamento → centro" },
  { slug: "turmas", nome: "Turmas", uso: "Turmas e carga horária (6 semestres)" },
  { slug: "avaliacoes-de-docencia", nome: "Avaliações de docência", uso: "Notas dadas pelos discentes por turma" },
  { slug: "matriculas-componentes", nome: "Matrículas em componentes", uso: "Alunos aptos a avaliar (taxa de resposta, preparada)" },
  { slug: "pesquisadores", nome: "Pesquisadores", uso: "Projetos de pesquisa por docente" },
  { slug: "bolsistas-de-iniciacao-cientifica", nome: "Bolsistas de iniciação científica", uso: "Orientações de IC" },
  { slug: "grupos-de-pesquisa", nome: "Grupos de pesquisa", uso: "Liderança de grupo" },
  { slug: "atividades-de-extensao", nome: "Atividades de extensão", uso: "Ações coordenadas e discentes envolvidos" },
  { slug: "ausencias", nome: "Ausências", uso: "Afastamentos, licenças e cessões" },
  { slug: "funcoes", nome: "Funções", uso: "Cargos de direção e chefia" },
  { slug: "projetos-de-ensino", nome: "Projetos de ensino", uso: "Ponte entre SIAPE e código de servidor" },
];

function Secao({ id, n, icone, titulo, children }: { id: string; n: string; icone?: ReactNode; titulo: string; children: ReactNode }) {
  return (
    <section aria-labelledby={`h-${id}`} id={id} className="grid scroll-mt-6 gap-4 border-t-2 border-hair pt-6">
      <h2 id={`h-${id}`} className="titulo flex items-center gap-3 text-[clamp(1.25rem,2.6vw,1.65rem)] leading-tight font-black uppercase">
        {icone}
        <span><span className="text-stamp">{n}.</span> {titulo}</span>
      </h2>
      {children}
    </section>
  );
}

const th = "rotulo px-3 py-2 text-left text-[11px] font-semibold";

export default async function Metodologia() {
  const { metadados: m } = await carregarResumoBuild();
  const q = m.qualidade as Qualidade;
  const pesos = m.metodologia.pesos;
  const peso = (d: (typeof DIMENSOES)[number]) => pesos[d.toUpperCase() as keyof typeof pesos];

  const tratamentos = [
    { t: "Amortecimento bayesiano", d: <>Cada turma vale (n × média + k × μ) / (n + k), com k = {fmtInt(m.metodologia.k_prior)} e μ = média do departamento no semestre. Turma de 2 alunos com média 10 mal mexe na nota; turma de 40 mexe bastante. O portal não publica quantos responderam, então n é o tamanho da turma.</> },
    { t: "Contagens em log(1 + x)", d: <>Os primeiros projetos ou orientações pesam mais do que os últimos de quem já tem muitos: de 0 para 3 vale mais do que de 20 para 23.</> },
    { t: "Régua do departamento", d: <>Min-Max dentro do departamento, do percentil {PCT.format(m.metodologia.winsor[0])} (vale 0) ao {PCT.format(m.metodologia.winsor[1])} (vale 100), para um caso extremo não achatar os colegas. Com menos de {m.metodologia.min_docentes_grupo} docentes, a régua é o centro.</> },
    { t: "Não observado não é zero", d: <>Se ninguém do grupo tem o dado (o dataset não cobre aquela unidade), o indicador é desconsiderado em vez de virar zero.</> },
  ];

  return (
    <article className="mx-auto grid max-w-4xl gap-10 text-[16px] leading-relaxed">
      <header className="grid gap-4 text-center">
        <p className="rotulo text-xs">Suplemento especial · metodologia v{m.metodologia.versao}</p>
        <h1 className="versalete text-[clamp(2.2rem,6vw,3.6rem)] leading-none font-black">Como calculamos</h1>
        <p className="mx-auto max-w-2xl italic">
          {m.ciclo} · semestres {m.periodos[0]} a {m.periodos.at(-1)}. Todo número publicado pode ser refeito a partir dos
          dados abertos e do código do projeto.
        </p>
      </header>

      <Secao id="formula" n="I" icone={<Compasso width={34} height={34} />} titulo="A fórmula">
        <div className="grid items-center gap-6 md:grid-cols-[1fr_13rem]">
          <div className="grid gap-4">
            <p className="maquina border border-hair bg-surface px-4 py-3 text-[14px]">
              Nota = {DIMENSOES.map((d, i) => (
                <span key={d}>{i > 0 && " + "}{PESO.format(peso(d))} × N<sub>{NOME_DIMENSAO[d]}</sub></span>
              ))}
            </p>
            <div>
              <div className="trilho flex h-9 w-full" role="img"
                aria-label={DIMENSOES.map((d) => `${NOME_DIMENSAO[d]} ${PCT.format(peso(d))}`).join(", ")}>
                {DIMENSOES.map((d) => (
                  <div key={d} className={`barra-dado flex h-full items-center justify-center border-r border-hair last:border-r-0 ${CLASSE_COR[d]} ${HACHURA[d]}`}
                    style={{ width: `${peso(d) * 100}%` }}>
                    <span className="maquina bg-surface px-1 text-[12px] font-bold">{PCT.format(peso(d))}</span>
                  </div>
                ))}
              </div>
              <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1">
                {DIMENSOES.map((d) => (
                  <li key={d} className="rotulo inline-flex items-center gap-2 text-[12px]"><Amostra d={d} />{NOME_DIMENSAO[d]}</li>
                ))}
              </ul>
            </div>
            <p className="capitular">
              Cada N vai de 0 a 100 e é a média ponderada dos indicadores da dimensão, já normalizados. Uma dimensão sem dado
              aplicável (por exemplo, Ensino de quem esteve afastado a janela inteira) <strong>não vira zero</strong>: ela sai
              da conta e o peso dela é redistribuído entre as demais. Quem exerceu direção ou chefia recebe, em seguida,
              +{fmtInt(m.metodologia.bonus_gestao)} pontos nessa nota (teto 100).
            </p>
          </div>
          <figure className="m-0 border border-hair bg-surface p-3 text-center">
            <Vitruviano className="mx-auto h-auto w-full max-w-[11rem]" />
            <figcaption className="rotulo mt-2 text-[11px]">Fig. 2 — Proporções: o peso de cada dimensão</figcaption>
          </figure>
        </div>
      </Secao>

      <Secao id="indicadores" n="II" icone={<Livro width={34} height={34} />} titulo="Indicadores">
        <div className="overflow-x-auto border border-hair bg-surface">
          <table className="w-full min-w-[38rem] text-[15px]">
            <thead>
              <tr className="border-b-2 border-hair">
                <th className={th}>Dimensão</th><th className={th}>Indicador</th>
                <th className={`${th} text-right`}>Peso</th><th className={th}>Fonte</th>
              </tr>
            </thead>
            <tbody>
              {m.indicadores.map((i) => {
                const d = CODIGO_DIMENSAO[i.dimensao];
                return (
                  <tr key={i.codigo} className="border-b border-dotted border-ink-2 align-top last:border-0">
                    <td className="px-3 py-2.5 whitespace-nowrap"><span className="rotulo inline-flex items-center gap-2 text-[12px]"><Amostra d={d} />{NOME_DIMENSAO[d]}</span></td>
                    <td className="px-3 py-2.5">
                      <div className="font-semibold">{i.nome}</div>
                      <div className="text-sm text-ink-2">{i.descricao}</div>
                    </td>
                    <td className="maquina num px-3 py-2.5 text-right font-bold">{PCT.format(i.peso_na_dimensao)}</td>
                    <td className="maquina px-3 py-2.5 text-[12px] text-ink-2">{i.dataset_fonte}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Secao>

      <Secao id="tratamento" n="III" icone={<Ampulheta width={34} height={34} />} titulo="Tratamento estatístico">
        <ol className="grid border-t border-l border-hair sm:grid-cols-2">
          {tratamentos.map((t, i) => (
            <li key={t.t} className={`grid gap-1.5 border-r border-b border-hair p-5 ${i === 0 ? "bg-ink text-surface" : "bg-surface"}`}>
              <span className={`maquina text-[13px] font-bold ${i === 0 ? "text-ouro-tinta" : ""}`}>{`${String(i + 1).padStart(2, "0")} //`}</span>
              <strong className="titulo text-lg leading-snug">{t.t}</strong>
              <p className={`text-[15px] ${i === 0 ? "" : "text-ink-2"}`}>{t.d}</p>
            </li>
          ))}
        </ol>
      </Secao>

      <Secao id="situacoes" n="IV" icone={<Pergaminho width={34} height={34} />} titulo="Situações funcionais">
        <p>
          Algumas situações da carreira mudam o que é justo cobrar de um docente. Elas aparecem como etiquetas nos cartões
          e podem ser usadas como filtro. A fonte é sempre o portal de dados abertos: <code className="maquina">ausencias</code>{" "}
          (afastamentos, licenças e cessões), <code className="maquina">funcoes</code> (cargos e funções) e{" "}
          <code className="maquina">docentes</code> (vínculo e admissão).
        </p>
        <dl className="grid gap-4">
          {SITUACOES_DESCRITAS.map((s) => (
            <div key={s.chave} className="moldura bg-surface px-5 py-4">
              <dt className="flex flex-wrap items-baseline justify-between gap-2 border-b border-dotted border-ink-2 pb-1.5">
                <span className="titulo text-lg font-bold">{s.nome}</span>
                {q.universo?.flags?.[s.chave] != null && (
                  <span className="maquina text-[12px] text-ink-2">{fmtInt(q.universo.flags[s.chave])} docentes neste ciclo</span>
                )}
              </dt>
              <dd className="mt-2 grid gap-1.5 text-[15px]">
                <p><strong>O que é:</strong> {s.oque}</p>
                <p><strong>Como identificamos:</strong> {s.como}</p>
                <p>
                  <strong>Efeito na nota:</strong>{" "}
                  {s.chave === "flag_cargo_gestao"
                    ? <>a carga didática não é cobrada (sem nenhuma turma, Ensino não se aplica) e a nota recebe <strong>+{fmtInt(m.metodologia.bonus_gestao)} pontos</strong>, com teto de 100.</>
                    : s.efeito}
                </p>
              </dd>
            </div>
          ))}
        </dl>
      </Secao>

      <Secao id="estrelas" n="V" icone={<Louro width={34} height={34} />} titulo="Estrelas e selos">
        <table className="w-full border border-hair bg-surface text-[15px]">
          <thead><tr className="border-b-2 border-hair"><th className={th}>Estrelas</th><th className={th}>Faixa</th><th className={th}>Rótulo</th></tr></thead>
          <tbody>
            {m.faixas.map((f) => (
              <tr key={f.estrelas} className="border-b border-dotted border-ink-2 last:border-0">
                <td className="px-3 py-2 text-stamp" aria-label={`${f.estrelas} estrelas`}>
                  {"★".repeat(f.estrelas)}<span className="text-ink-2">{"☆".repeat(5 - f.estrelas)}</span>
                </td>
                <td className="maquina num px-3 py-2">{fmt1(f.score_min)} a {fmt1(Math.min(f.score_max, 100))}</td>
                <td className="rotulo px-3 py-2 text-[12px] font-semibold text-stamp">{f.rotulo}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <dl className="grid gap-3 sm:grid-cols-2">
          {m.selos.map((s) => (
            <div key={s.codigo} className="border border-hair bg-surface px-4 py-3">
              <dt className="rotulo text-[12px] font-semibold"><span aria-hidden className="text-ouro">◆ </span>{s.nome}</dt>
              <dd className="mt-1 text-sm text-ink-2">{s.criterio}</dd>
            </div>
          ))}
        </dl>
      </Secao>

      <Secao id="ligacao" n="VI" icone={<Brasao width={34} height={42} />} titulo="Quem é quem: ligação entre os dados">
        <p className="capitular">
          Cada dataset identifica o docente de um jeito: SIAPE, um código interno do SIGAA, um código de servidor ou só o
          nome. As ligações são feitas por pontes confirmadas (a turma avaliada, por exemplo), e nunca só por um nome que tenha
          homônimo. Quando a ligação automática não basta, conferimos a página pública de cada candidato no SIGAA: se as
          ações, projetos ou turmas pendentes aparecem lá, o vínculo está confirmado pelo próprio sistema. Na dúvida, o
          registro fica em quarentena para revisão humana e não soma pontos.
        </p>
        {q.universo && (
          <dl className="grid grid-cols-2 border-y border-hair sm:grid-cols-4">
            {[
              ["Docentes do quadro", fmtInt(q.universo.docentes_quadro)],
              ["Avaliações vinculadas", q.ensino?.taxa_vinculo_avaliacoes != null ? PCT.format(q.ensino.taxa_vinculo_avaliacoes) : "—"],
              ["Orientações de IC vinculadas", q.pesquisa?.taxa_vinculo_ic != null ? PCT.format(q.pesquisa.taxa_vinculo_ic) : "—"],
              ["Ações de extensão vinculadas", q.extensao?.taxa_vinculo_extensao != null ? PCT.format(q.extensao.taxa_vinculo_extensao) : "—"],
            ].map(([r, v], i) => (
              <div key={r} className={`flex flex-col-reverse items-center gap-1 px-2 py-4 text-center ${i ? "border-l border-dashed border-hair" : ""}`}>
                <dt className="rotulo text-[11px]">{r}</dt>
                <dd className="titulo num text-3xl font-black">{v}</dd>
              </div>
            ))}
          </dl>
        )}
        <p className="text-sm italic text-ink-2">
          Avaliações sem vínculo são, em sua maioria, de ex-docentes, aposentados e substitutos, que estão fora do ranking. Na
          extensão, parte das ações é coordenada por servidores técnicos.
        </p>
      </Secao>

      <Secao id="fontes" n="VII" icone={<Globo width={34} height={34} />} titulo="Fontes">
        <p>
          Tudo vem do portal de dados abertos da UFRN, exceto a dimensão de transparência, que lê as abas públicas do SIGAA.
          Cada execução guarda o sha256 de cada arquivo baixado: com os mesmos arquivos e o mesmo código, o resultado é idêntico.
        </p>
        <ul className="grid gap-x-8 sm:grid-cols-2">
          {FONTES.map((f) => (
            <li key={f.slug}>
              <a href={`https://dados.ufrn.br/dataset/${f.slug}`} target="_blank" rel="noreferrer"
                className="leitura grid grid-cols-[1fr_auto] items-baseline gap-x-3 py-2.5">
                <span>
                  <span className="titulo font-bold">{f.nome}</span>
                  <span className="block text-sm text-ink-2">{f.uso}</span>
                </span>
                <span aria-hidden className="text-lg">↗</span>
              </a>
            </li>
          ))}
          <li>
            <a href="https://sigaa.ufrn.br/sigaa/public/docente/busca_docentes.jsf" target="_blank" rel="noreferrer"
              className="leitura grid grid-cols-[1fr_auto] items-baseline gap-x-3 py-2.5">
              <span>
                <span className="titulo font-bold">Páginas públicas do SIGAA</span>
                <span className="block text-sm text-ink-2">Perfil, Lattes e confirmação de vínculos</span>
              </span>
              <span aria-hidden className="text-lg">↗</span>
            </a>
          </li>
          <li>
            <a href="https://ranking-docentes-ufrn-api.onrender.com/docs" target="_blank" rel="noreferrer"
              className="leitura grid grid-cols-[1fr_auto] items-baseline gap-x-3 py-2.5">
              <span>
                <span className="titulo font-bold">API pública deste ranking</span>
                <span className="block text-sm text-ink-2">Os mesmos dados em JSON, com documentação</span>
              </span>
              <span aria-hidden className="text-lg">↗</span>
            </a>
          </li>
        </ul>
      </Secao>

      <Secao id="relatos" n="VIII" titulo="Relatos de estudantes (fora da nota)">
        <p>
          No cartão de cada docente, estudantes podem relatar, de forma anônima, se foram <strong>aprovados ou reprovados</strong> numa
          disciplina que o docente lecionou na janela do ranking (a lista vem do dataset <code className="maquina">turmas</code>).
          Os relatos <strong>não entram na nota nem nas estrelas</strong>: servem só para consulta e para filtrar a lista por taxa de
          aprovação relatada ou por disciplina.
        </p>
        <p className="text-[15px] text-ink-2">
          Não há login: cada navegador ou celular guarda um código aleatório, e o servidor só armazena o hash dele, para que a pessoa possa
          trocar ou desfazer o próprio relato (um por disciplina). Há limite de envios por hora. Os relatos não são verificados, e a taxa
          aparece sempre junto com o número de relatos que a sustenta.
        </p>
      </Secao>

      <Secao id="limitacoes" n="IX" titulo="Limitações">
        <ul className="grid gap-2">
          <li>— O ranking mede só o que está em dados abertos. Publicações e orientações de pós-graduação têm dados no portal apenas até 2020 e não entram.</li>
          <li>— A pesquisa usa a contagem atual de projetos por pesquisador, porque o portal não publica o coordenador de cada projeto.</li>
          <li>— A extensão credita só o coordenador. Membros de equipe não aparecem nos dados.</li>
          <li>— Parte da docência do ensino básico (NEI, escolas) pode não estar no dataset de turmas.</li>
          <li>— As notas são relativas ao departamento e mudam quando colegas entram ou saem.</li>
        </ul>
      </Secao>

      <Secao id="privacidade" n="X" icone={<Pergaminho width={34} height={34} />} titulo="Privacidade">
        <p>
          São usados apenas dados funcionais que a UFRN já publica. A página pública do SIGAA traz o currículo Lattes completo,
          mas só guardamos quais campos estão preenchidos, o link e a data de atualização do Lattes, e links que o próprio
          docente declarou. Não são usados dados de redes sociais nem contagens de seguidores.
        </p>
      </Secao>
    </article>
  );
}
