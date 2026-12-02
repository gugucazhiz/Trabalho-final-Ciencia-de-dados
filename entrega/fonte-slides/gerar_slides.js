// Gera entrega/Apresentacao-Ranking-Docentes-UFRN.pptx
// Uso: NODE_PATH=<pasta com pptxgenjs, react, react-dom, react-icons, sharp> node gerar_slides.js <apply_theme.js>
// Números do ciclo 2025.2 (data/curated/real/ciclo_20252/relatorio_qualidade.json e etl/curadoria).
"use strict";
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");

const SAIDA = path.resolve(__dirname, "..", "Apresentacao-Ranking-Docentes-UFRN.pptx");
const { applyTheme } = require(process.argv[2]);

// ------------------------------------------------------------------ tema
// Dimensões = slots 1–4 da paleta categórica validada para daltonismo (a mesma do site).
const THEME = {
  name: "Ranking Docentes UFRN",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1B1B", lt1: "FFFFFF", dk2: "1B2433", lt2: "F2F4F7",
    accent1: "257DE0", // Ensino
    accent2: "F47230", // Pesquisa
    accent3: "00B894", // Extensão
    accent4: "F2A600", // Transparência
    accent5: "6A4CE2", // destaque neutro (situações, curadoria)
    accent6: "5F6B7A", // tinta secundária
    hlink: "1757AC", folHlink: "6A4CE2",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Ranking dos Docentes da UFRN";
pres.subject = "Metodologia, curadoria e banco de dados";
pres.author = "Projeto Ranking dos Docentes da UFRN";
const C = pres.SchemeColor;
const ESCURO = "1B2433";

const DIM = {
  ensino: { nome: "Ensino", cor: C.accent1, hex: HEX.accent1, texto: C.background1, icone: fa.FaChalkboardTeacher },
  pesquisa: { nome: "Pesquisa", cor: C.accent2, hex: HEX.accent2, texto: C.background1, icone: fa.FaFlask },
  extensao: { nome: "Extensão", cor: C.accent3, hex: HEX.accent3, texto: C.text1, icone: fa.FaHandsHelping },
  digital: { nome: "Transparência", cor: C.accent4, hex: HEX.accent4, texto: C.text1, icone: fa.FaEye },
};

// ------------------------------------------------------------------ layouts
const RODAPE = "Ranking dos Docentes da UFRN · ciclo 2025.2 · dados.ufrn.br";
pres.defineSlideMaster({
  title: "TITULO",
  background: { color: ESCURO },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.25, w: 8.8, h: 1.1, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitulo", type: "body", x: 0.6, y: 2.45, w: 8.8, h: 0.8, fontSize: 18, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECAO",
  background: { color: ESCURO },
  objects: [
    { placeholder: { options: { name: "numero", type: "body", x: 0.6, y: 1.35, w: 3, h: 0.9, fontSize: 48, bold: true, color: C.accent4, margin: 0 }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 2.25, w: 8.8, h: 0.9, fontSize: 36, bold: true, color: C.background1, align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "resumo", type: "body", x: 0.6, y: 3.2, w: 8.4, h: 0.8, fontSize: 16, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.background2, align: "right" },
});
pres.defineSlideMaster({
  title: "CONTEUDO",
  background: { color: "FFFFFF" },
  margin: [0.3, 0.5, 0.5, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.6, fontSize: 26, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: RODAPE, options: { x: 0.5, y: 5.2, w: 7, h: 0.25, fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.accent6, align: "right" },
});
pres.defineSlideMaster({
  title: "VIDEO",
  background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9, h: 0.6, fontSize: 26, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { rect: { x: 1.445, y: 1.05, w: 7.11, h: 4.0, fill: { color: "F2F4F7" }, line: { color: "5F6B7A", width: 1.25, dashType: "dash" } } },
    { text: { text: "Área reservada para o vídeo demonstrativo (16:9)", options: { x: 1.445, y: 4.6, w: 7.11, h: 0.35, fontSize: 11, color: C.accent6, align: "center", margin: 0 } } },
    { placeholder: { options: { name: "video", type: "media", x: 1.445, y: 1.05, w: 7.11, h: 4.0, color: C.accent6 }, text: "Clique no ícone para inserir o vídeo demonstrativo" } },
    { text: { text: RODAPE, options: { x: 0.5, y: 5.2, w: 7, h: 0.25, fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.25, fontSize: 10, color: C.accent6, align: "right" },
});
pres.defineSlideMaster({
  title: "ENCERRAMENTO",
  background: { color: ESCURO },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.4, w: 8.8, h: 1.2, fontSize: 36, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "corpo", type: "body", x: 0.6, y: 2.75, w: 8.8, h: 1.2, fontSize: 16, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});

// ------------------------------------------------------------------ utilidades
const cacheIcones = new Map();
async function icone(Comp, corHex) {
  const chave = `${Comp.name}-${corHex}`;
  if (!cacheIcones.has(chave)) {
    const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { size: 256, color: `#${corHex}` }));
    const png = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
    cacheIcones.set(chave, "image/png;base64," + png.toString("base64"));
  }
  return cacheIcones.get(chave);
}

/** Ícone branco (ou escuro) dentro de um círculo colorido: o motivo visual da apresentação. */
async function circulo(slide, Comp, { x, y, d = 0.5, cor, corHex, iconeHex = "FFFFFF", nome }) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: cor }, line: { color: cor, width: 0 }, objectName: `${nome} - círculo` });
  const p = d * 0.24;
  slide.addImage({ data: await icone(Comp, iconeHex), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, altText: nome, objectName: `${nome} - ícone` });
}

function cartao(slide, { x, y, w, h, fill = C.background2, nome }) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0 }, objectName: nome,
  });
}

function texto(slide, conteudo, opts) {
  slide.addText(conteudo, { isTextBox: true, margin: 0, valign: "top", color: C.text1, fontSize: 14, ...opts });
}

const fmt = (n) => n.toLocaleString("pt-BR");

// ------------------------------------------------------------------ slides
async function montar() {
  // 1 ---------------------------------------------------------------- capa
  pres.addSection({ title: "Abertura" });
  let s = pres.addSlide({ masterName: "TITULO", sectionTitle: "Abertura" });
  s.addText("Ranking dos Docentes da UFRN", { placeholder: "title" });
  s.addText("Um ranking transparente e auditável a partir de dados abertos oficiais", { placeholder: "subtitulo" });
  const dims = Object.values(DIM);
  for (let i = 0; i < dims.length; i++) {
    const x = 0.6 + i * 2.2;
    await circulo(s, dims[i].icone, { x, y: 3.65, d: 0.55, cor: dims[i].cor, iconeHex: i >= 2 ? "1B1B1B" : "FFFFFF", nome: dims[i].nome });
    texto(s, dims[i].nome, { x: x + 0.68, y: 3.75, w: 1.4, h: 0.35, fontSize: 15, color: C.background1, bold: true });
  }
  texto(s, "Ciclo 2025.2 · semestres 2023.1 a 2025.2 · metodologia v1.1.0", { x: 0.6, y: 4.7, w: 8.8, h: 0.3, fontSize: 12, color: C.background2 });
  s.addNotes("Apresentação do projeto Ranking dos Docentes da UFRN. A proposta: uma nota de 0 a 100 por docente, calculada só com dados abertos oficiais, em que qualquer pessoa consegue abrir e refazer a conta. Quatro dimensões: ensino, pesquisa, extensão e transparência.");

  // 2 ---------------------------------------------------------------- por quê
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura" });
  s.addText("Por que um ranking de docentes?", { placeholder: "title" });
  texto(s, [
    { text: "O trabalho docente já está registrado, mas espalhado em datasets que quase ninguém cruza.", options: { breakLine: true, paraSpaceAfter: 10 } },
    { text: "Inspirado no Ranking dos Políticos e no Circular UFRN", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Só dados oficiais: dados.ufrn.br e páginas públicas do SIGAA", options: { bullet: true, breakLine: true, paraSpaceAfter: 6 } },
    { text: "Nota de 0 a 100, estrelas e selos, com a conta aberta", options: { bullet: true } },
  ], { x: 0.5, y: 1.2, w: 4.1, h: 3.6, fontSize: 16 });
  const principios = [
    [fa.FaSearch, "Transparente", "Toda nota se decompõe indicador por indicador"],
    [fa.FaShieldAlt, "Auditável", "Dados oficiais, código aberto e hash de cada arquivo"],
    [fa.FaBalanceScale, "Justo", "Comparação dentro do departamento; afastamento não pune"],
    [fa.FaUserCheck, "Prudente", "Na dúvida sobre quem é quem, o registro não pontua"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 4.9 + (i % 2) * 2.35, y = 1.2 + Math.floor(i / 2) * 1.95;
    cartao(s, { x, y, w: 2.2, h: 1.8, nome: `Princípio ${principios[i][1]}` });
    await circulo(s, principios[i][0], { x: x + 0.2, y: y + 0.2, d: 0.48, cor: C.accent5, nome: principios[i][1] });
    texto(s, principios[i][1], { x: x + 0.2, y: y + 0.8, w: 1.85, h: 0.3, fontSize: 15, bold: true });
    texto(s, principios[i][2], { x: x + 0.2, y: y + 1.1, w: 1.85, h: 0.6, fontSize: 12, color: C.accent6 });
  }
  s.addNotes("O problema: avaliação discente, projetos, orientações e extensão existem em sistemas separados. A proposta segue quatro princípios. O mais importante é a prudência: preferimos deixar de creditar um registro a creditar a pessoa errada.");

  // 3 ---------------------------------------------------------------- pipeline
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Abertura" });
  s.addText("Do dado aberto ao ranking", { placeholder: "title" });
  const etapas = [
    [fa.FaCloudDownloadAlt, "Extração", "15 datasets do dados.ufrn.br, com cache e sha256"],
    [fa.FaBroom, "Limpeza", "Datas, nomes, acentos e status padronizados"],
    [fa.FaIdCard, "Identidade", "SIAPE como chave única de cada docente"],
    [fa.FaCalculator, "Indicadores", "10 indicadores, normalizados por departamento"],
    [fa.FaGlobe, "Publicação", "Base curada em 23 tabelas e site estático"],
  ];
  for (let i = 0; i < 5; i++) {
    const x = 0.5 + i * 1.87;
    cartao(s, { x, y: 1.2, w: 1.57, h: 2.2, nome: `Etapa ${i + 1}` });
    await circulo(s, etapas[i][0], { x: x + 0.18, y: 1.38, d: 0.48, cor: C.text2, nome: etapas[i][1] });
    texto(s, `${i + 1}. ${etapas[i][1]}`, { x: x + 0.18, y: 1.98, w: 1.3, h: 0.3, fontSize: 14, bold: true });
    texto(s, etapas[i][2], { x: x + 0.18, y: 2.32, w: 1.3, h: 1.0, fontSize: 12, color: C.accent6 });
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.61, y: 2.2, w: 0.22, h: 0.22, fill: { color: C.accent6 }, line: { color: C.accent6, width: 0 }, objectName: `Seta ${i + 1}` });
  }
  const numeros = [["2.865", "docentes no cadastro"], ["2.419", "do quadro permanente"], ["2.391", "ranqueados"], ["6", "semestres (2023.1–2025.2)"]];
  numeros.forEach(([n, rot], i) => {
    const x = 0.5 + i * 2.3;
    texto(s, n, { x, y: 3.75, w: 2.1, h: 0.6, fontSize: 32, bold: true, color: C.text2, fontFace: THEME.headFontFace });
    texto(s, rot, { x, y: 4.35, w: 2.1, h: 0.35, fontSize: 12, color: C.accent6 });
  });
  s.addNotes("O pipeline é reprodutível: cada arquivo baixado tem o sha256 registrado. Substitutos, temporários e visitantes ficam fora (contratos curtos); 28 cedidos aparecem mas sem posição.");

  // 4 ---------------------------------------------------------------- seção banco
  pres.addSection({ title: "Banco de dados" });
  s = pres.addSlide({ masterName: "SECAO", sectionTitle: "Banco de dados" });
  s.addText("01", { placeholder: "numero" });
  s.addText("Banco de dados", { placeholder: "title" });
  s.addText("As fontes, a modelagem dimensional e o problema de saber quem é quem", { placeholder: "resumo" });

  // 5 ---------------------------------------------------------------- fontes
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Banco de dados" });
  s.addText("15 datasets oficiais e o SIGAA público", { placeholder: "title" });
  const fontes = [
    [fa.FaUsers, "Cadastro", C.accent6, "FFFFFF", "docentes · pessoas (servidores) · unidades · unidades-academicas"],
    [DIM.ensino.icone, "Ensino", DIM.ensino.cor, "FFFFFF", "turmas · avaliacoes-de-docencia · matriculas-componentes · componentes-curriculares"],
    [DIM.pesquisa.icone, "Pesquisa", DIM.pesquisa.cor, "FFFFFF", "pesquisadores · bolsistas-de-iniciacao-cientifica · grupos-de-pesquisa"],
    [DIM.extensao.icone, "Extensão", DIM.extensao.cor, "1B1B1B", "atividades-de-extensao (10.481 ações válidas na janela)"],
    [fa.FaUserClock, "Situações funcionais", C.accent5, "FFFFFF", "ausencias (afastamentos, licenças, cessões) · funcoes (cargos)"],
    [DIM.digital.icone, "Transparência e ligação", DIM.digital.cor, "1B1B1B", "perfis públicos do SIGAA (2.417) · projetos-de-ensino (ponte SIAPE ↔ servidor)"],
  ];
  for (let i = 0; i < 6; i++) {
    const x = 0.5 + (i % 3) * 3.05, y = 1.15 + Math.floor(i / 3) * 1.95;
    cartao(s, { x, y, w: 2.9, h: 1.8, nome: `Fonte ${fontes[i][1]}` });
    await circulo(s, fontes[i][0], { x: x + 0.2, y: y + 0.2, d: 0.45, cor: fontes[i][2], iconeHex: fontes[i][3], nome: fontes[i][1] });
    texto(s, fontes[i][1], { x: x + 0.78, y: y + 0.27, w: 2.0, h: 0.35, fontSize: 15, bold: true });
    texto(s, fontes[i][4], { x: x + 0.2, y: y + 0.8, w: 2.55, h: 0.9, fontSize: 12, color: C.accent6 });
  }
  s.addNotes("Os datasets vêm da API CKAN do dados.ufrn.br, cerca de 800 MB por ciclo. Os cabeçalhos foram lidos dos CSVs reais antes da modelagem. A página pública do SIGAA entra por dois motivos: medir transparência e confirmar vínculos duvidosos.");

  // 6 ---------------------------------------------------------------- estrela
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Banco de dados" });
  s.addText("Modelagem: esquema estrela em PostgreSQL", { placeholder: "title" });
  const fato = { x: 2.5, y: 2.5, w: 1.75, h: 1.0 };
  const cx = fato.x + fato.w / 2, cy = fato.y + fato.h / 2;
  const dimsBox = [
    ["dim_docente (SCD2)", 0.45, 1.2], ["dim_unidade", 4.35, 1.2],
    ["dim_situacao_funcional", 0.45, 2.72], ["dim_ciclo_apuracao", 4.35, 2.72],
    ["dim_metodologia", 0.45, 4.25], ["dim_faixa_classificacao", 4.35, 4.25],
  ];
  for (const [, bx, by] of dimsBox) { // linhas primeiro, por baixo das caixas
    const dx = bx + 0.975, dy = by + 0.275;
    const x = Math.min(dx, cx), y = Math.min(dy, cy), w = Math.abs(dx - cx), h = Math.abs(dy - cy);
    const flipV = (dx < cx) !== (dy < cy);
    s.addShape(pres.shapes.LINE, { x, y, w, h: h || 0.001, flipV, line: { color: C.accent6, width: 1.25 }, objectName: "Ligação" });
  }
  for (const [nome, bx, by] of dimsBox) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: bx, y: by, w: 1.95, h: 0.55, rectRadius: 0.06, fill: { color: C.background1 }, line: { color: C.accent6, width: 1 }, objectName: nome });
    texto(s, nome, { x: bx, y: by, w: 1.95, h: 0.55, fontSize: 12, align: "center", valign: "middle" });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { ...fato, rectRadius: 0.08, fill: { color: C.text2 }, line: { color: C.text2, width: 0 }, objectName: "fato_ranking_docente" });
  texto(s, [
    { text: "fato_ranking_docente", options: { bold: true, breakLine: true } },
    { text: "docente × ciclo", options: { fontSize: 11 } },
  ], { x: fato.x, y: fato.y, w: fato.w, h: fato.h, fontSize: 12, color: C.background1, align: "center", valign: "middle" });
  texto(s, [
    { text: "3 camadas", options: { bold: true, fontSize: 15, breakLine: true } },
    { text: "stg (cópia fiel) → core (identidade) → dw (estrela)", options: { color: C.accent6, breakLine: true, paraSpaceAfter: 10 } },
    { text: "23 tabelas", options: { bold: true, fontSize: 15, breakLine: true } },
    { text: "11 dimensões, 8 fatos e 1 ponte de selos", options: { color: C.accent6, breakLine: true, paraSpaceAfter: 10 } },
    { text: "Auditável por construção", options: { bold: true, fontSize: 15, breakLine: true } },
    { text: "Cada ciclo guarda a versão da metodologia e o hash dos insumos; 24.190 linhas de decomposição refazem cada nota", options: { color: C.accent6 } },
  ], { x: 6.7, y: 1.2, w: 2.8, h: 3.7, fontSize: 13 });
  s.addNotes("Fato central: uma linha por docente e ciclo, com as notas das quatro dimensões, os pesos efetivamente aplicados, o bônus, as estrelas e a posição. Fatos de base guardam as turmas avaliadas (41.826), as ações de extensão (7.264) e as orientações de IC (7.696). A dimensão de docente é SCD tipo 2: uma mudança de lotação não reescreve o passado.");

  // 7 ---------------------------------------------------------------- identidade
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Banco de dados" });
  s.addText("Quem é quem: uma pessoa, quatro chaves", { placeholder: "title" });
  const ids = [
    ["SIAPE", "docentes, turmas, ausências, funções"],
    ["id_docente (SIGAA)", "avaliações discentes"],
    ["id_servidor", "pesquisadores, IC, grupos"],
    ["só o nome", "ações de extensão"],
  ];
  ids.forEach(([id, onde], i) => {
    const y = 1.2 + i * 0.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y, w: 1.9, h: 0.5, rectRadius: 0.25, fill: { color: i === 3 ? C.accent2 : C.text2 }, line: { color: C.text2, width: 0 }, objectName: `Identificador ${id}` });
    texto(s, id, { x: 0.5, y, w: 1.9, h: 0.5, fontSize: 13, bold: true, color: C.background1, align: "center", valign: "middle" });
    texto(s, onde, { x: 2.55, y, w: 2.2, h: 0.5, fontSize: 13, valign: "middle" });
  });
  texto(s, "Cascata de vínculo (confiança)", { x: 5.1, y: 1.15, w: 4.4, h: 0.3, fontSize: 14, bold: true });
  const cascata = [
    ["Direto pelo SIAPE", 1.0], ["Ponte pela turma avaliada", 0.99], ["Ponte pelos projetos de ensino", 0.99],
    ["Confirmado no SIGAA público", 0.98], ["Nome idêntico + mesma unidade", 0.95], ["Nome único em toda a UFRN", 0.85],
  ];
  cascata.forEach(([rot, conf], i) => {
    const y = 1.55 + i * 0.4;
    s.addShape(pres.shapes.RECTANGLE, { x: 5.1, y, w: 3.7, h: 0.32, fill: { color: C.background2 }, line: { color: C.background2, width: 0 }, objectName: `Trilho ${rot}` });
    s.addShape(pres.shapes.RECTANGLE, { x: 5.1, y, w: 3.7 * (conf - 0.5) / 0.5, h: 0.32, fill: { color: C.accent1, transparency: 20 }, line: { color: C.accent1, width: 0 }, objectName: `Barra ${rot}` });
    texto(s, rot, { x: 5.2, y, w: 3.3, h: 0.32, fontSize: 12, color: C.background1, bold: true, valign: "middle" });
    texto(s, conf.toFixed(2).replace(".", ","), { x: 8.9, y, w: 0.6, h: 0.32, fontSize: 12, bold: true, align: "right", valign: "middle" });
  });
  texto(s, "Dúvida (homônimo, nome parecido) → quarentena: não pontua", { x: 5.1, y: 4.0, w: 4.4, h: 0.3, fontSize: 12, color: C.accent6, italic: true });
  cartao(s, { x: 0.5, y: 4.4, w: 9.0, h: 0.6, nome: "Validação" });
  texto(s, [
    { text: "Validado nos dados reais: ", options: { bold: true } },
    { text: "2.023 id_docente ligados ao SIAPE sem nenhum conflito · 3.945 de 3.945 coordenadores com nome idêntico" },
  ], { x: 0.7, y: 4.4, w: 8.6, h: 0.6, fontSize: 13, valign: "middle" });
  s.addNotes("Este é o problema central do banco. Cada dataset identifica o docente de um jeito. A extensão só traz o nome, e há homônimos inclusive com técnicos. A cascata vai do vínculo mais seguro ao menos seguro; abaixo de 0,85 o registro vai para quarentena e não soma pontos. As barras mostram a confiança de cada nível, que vai de 0,85 a 1,00.");

  // 8 ---------------------------------------------------------------- seção metodologia
  pres.addSection({ title: "Metodologia" });
  s = pres.addSlide({ masterName: "SECAO", sectionTitle: "Metodologia" });
  s.addText("02", { placeholder: "numero" });
  s.addText("Metodologia", { placeholder: "title" });
  s.addText("A fórmula, os indicadores, o tratamento estatístico e a razão de cada escolha", { placeholder: "resumo" });

  // 9 ---------------------------------------------------------------- fórmula
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Metodologia" });
  s.addText("A fórmula e o peso de cada dimensão", { placeholder: "title" });
  texto(s, "Score = 0,35·Ensino + 0,30·Pesquisa + 0,20·Extensão + 0,15·Transparência", { x: 0.5, y: 1.12, w: 9, h: 0.4, fontSize: 17, bold: true, color: C.text2, fontFace: THEME.headFontFace });
  const pesos = [["ensino", 0.35], ["pesquisa", 0.30], ["extensao", 0.20], ["digital", 0.15]];
  let px = 0.5;
  for (const [d, p] of pesos) {
    const w = 9 * p - 0.03;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: px, y: 1.7, w, h: 0.42, rectRadius: 0.05, fill: { color: DIM[d].cor }, line: { color: DIM[d].cor, width: 0 }, objectName: `Peso ${DIM[d].nome}` });
    texto(s, `${Math.round(p * 100)}%`, { x: px + 0.1, y: 1.7, w: w - 0.15, h: 0.42, fontSize: 14, bold: true, color: DIM[d].texto, valign: "middle" });
    px += 9 * p;
  }
  const porques = [
    ["ensino", "Atividade-fim de todo docente e a mais bem coberta: 41.826 turmas avaliadas"],
    ["pesquisa", "Produção de conhecimento e formação de pesquisadores: 7.696 orientações de IC"],
    ["extensao", "Terceiro pilar da universidade; o portal só identifica quem coordena"],
    ["digital", "Um proxy de prestação de contas, por isso o menor peso"],
  ];
  for (let i = 0; i < 4; i++) {
    const d = porques[i][0], x = 0.5 + i * 2.3;
    cartao(s, { x, y: 2.35, w: 2.15, h: 2.1, nome: `Justificativa ${DIM[d].nome}` });
    await circulo(s, DIM[d].icone, { x: x + 0.2, y: 2.52, d: 0.45, cor: DIM[d].cor, iconeHex: d === "extensao" || d === "digital" ? "1B1B1B" : "FFFFFF", nome: DIM[d].nome });
    texto(s, DIM[d].nome, { x: x + 0.72, y: 2.6, w: 1.4, h: 0.3, fontSize: 14, bold: true });
    texto(s, porques[i][1], { x: x + 0.2, y: 3.1, w: 1.8, h: 1.25, fontSize: 12, color: C.accent6 });
  }
  texto(s, [
    { text: "+5 pontos", options: { bold: true } },
    { text: " para quem exerceu direção ou chefia (teto 100) · dimensão sem dado aplicável tem o peso redistribuído entre as outras" },
  ], { x: 0.5, y: 4.62, w: 9, h: 0.4, fontSize: 12, color: C.accent6 });
  s.addNotes("Os pesos refletem a missão da universidade: ensino primeiro, porque todo docente ensina e é a dimensão com dados mais completos; pesquisa e extensão completam o tripé; transparência pesa menos porque é um proxy. Uma dimensão sem dado aplicável não vira zero: sai da conta e o peso dela vai para as demais. O bônus de 5 pontos reconhece o tempo dedicado à gestão.");

  // 10 ---------------------------------------------------------------- indicadores
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Metodologia" });
  s.addText("10 indicadores em 4 dimensões", { placeholder: "title" });
  const inds = {
    ensino: [["Avaliação discente", "amortecida pelo tamanho da turma", "70%"], ["Carga horária didática", "por semestre disponível", "30%"]],
    pesquisa: [["Projetos de pesquisa", "coordenação conta em dobro", "45%"], ["Orientações de IC", "iniciadas na janela", "40%"], ["Liderança de grupo", "grupo consolidado", "15%"]],
    extensao: [["Ações coordenadas", "Programa 3 · Projeto 2 · demais 1", "70%"], ["Discentes envolvidos", "nas ações coordenadas", "30%"]],
    digital: [["Perfil no SIGAA", "5 campos públicos", "45%"], ["Lattes atualizado", "até 6 meses = pleno", "45%"], ["Canais declarados", "GitHub, YouTube, site", "10%"]],
  };
  const ordem = ["ensino", "pesquisa", "extensao", "digital"];
  for (let i = 0; i < 4; i++) {
    const d = ordem[i], x = 0.5 + i * 2.3;
    await circulo(s, DIM[d].icone, { x, y: 1.15, d: 0.48, cor: DIM[d].cor, iconeHex: d === "extensao" || d === "digital" ? "1B1B1B" : "FFFFFF", nome: DIM[d].nome });
    texto(s, DIM[d].nome, { x: x + 0.6, y: 1.24, w: 1.5, h: 0.32, fontSize: 15, bold: true });
    inds[d].forEach(([nome, det, peso], j) => {
      const y = 1.85 + j * 0.95;
      cartao(s, { x, y, w: 2.15, h: 0.82, nome: `Indicador ${nome}` });
      texto(s, nome, { x: x + 0.12, y: y + 0.1, w: 1.95, h: 0.3, fontSize: 13, bold: true });
      texto(s, peso, { x: x + 1.55, y: y + 0.44, w: 0.48, h: 0.3, fontSize: 13, bold: true, align: "right", color: C.text2 });
      texto(s, det, { x: x + 0.12, y: y + 0.42, w: 1.45, h: 0.36, fontSize: 11, color: C.accent6 });
    });
  }
  texto(s, "Contagens em escala log(1 + x) · a autoavaliação do aluno não entra · seguidores e popularidade não são medidos", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, color: C.accent6 });
  s.addNotes("Os pesos dentro de cada dimensão também são públicos. A autoavaliação do aluno não entra porque avalia o aluno, não o docente. Na transparência medimos se o perfil público está preenchido e atualizado, nunca popularidade, para não favorecer áreas com mais cultura de redes sociais.");

  // 11 ---------------------------------------------------------------- tratamento
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Metodologia" });
  s.addText("Tratamento estatístico e por que ele existe", { placeholder: "title" });
  const tecnicas = [
    [fa.FaUsers, "Amortecimento bayesiano", "Turma pequena não decide a nota: (n·média + 10·média do depto) ÷ (n + 10). Média 10 em turma de 2 alunos vira 9,42; em turma de 40, 9,86."],
    [fa.FaSortAmountUp, "Escala log(1 + x)", "Os primeiros projetos e orientações pesam mais do que o 21º: premia atuar, sem premiar volume sem fim."],
    [fa.FaCompressArrowsAlt, "Winsorização p5–p95", "A régua vai do percentil 5 ao 95 do grupo: um único caso extremo não achata a nota dos colegas."],
    [fa.FaBalanceScale, "Min-Max por departamento", "Cada docente é comparado com os pares da mesma área; departamento com menos de 5 docentes usa o centro."],
    [fa.FaEquals, "Ausente não é zero", "Sem dado aplicável, a dimensão sai da conta e o peso é redistribuído; indicador que ninguém do grupo tem é ignorado."],
  ];
  for (let i = 0; i < tecnicas.length; i++) {
    const y = 1.1 + i * 0.78;
    await circulo(s, tecnicas[i][0], { x: 0.5, y: y + 0.08, d: 0.48, cor: C.accent5, nome: tecnicas[i][1] });
    texto(s, tecnicas[i][1], { x: 1.15, y: y + 0.15, w: 2.6, h: 0.4, fontSize: 14, bold: true });
    texto(s, tecnicas[i][2], { x: 3.85, y: y + 0.03, w: 5.65, h: 0.68, fontSize: 12, color: C.accent6, valign: "middle" });
  }
  s.addNotes("Cada técnica responde a um risco de injustiça. O amortecimento evita que uma turma de dois alunos defina a nota; como o portal não publica quantos alunos responderam, usamos o tamanho da turma. A normalização por departamento evita comparar Medicina com Letras. Ausente não é zero: quem está afastado não leva zero em ensino.");

  // 12 ---------------------------------------------------------------- situações
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Metodologia" });
  s.addText("Ninguém é punido por estar fora de sala", { placeholder: "title" });
  const sits = [
    [fa.FaUserTie, "Direção/chefia", 232, "Carga didática não cobrada e +5 pontos no score"],
    [fa.FaHeartbeat, "Licença", 151, "Semestres de licença saem da conta da carga didática"],
    [fa.FaPlaneDeparture, "Afastamento p/ capacitação", 387, "Mestrado, doutorado e pós-doc: mesmo tratamento"],
    [fa.FaSeedling, "Ingresso recente", 200, "Só informa: histórico ainda curto"],
    [fa.FaSignOutAlt, "Cedido", 28, "Trabalha em outro órgão: fica fora da ordenação"],
  ];
  for (let i = 0; i < 5; i++) {
    const x = 0.5 + i * 1.83;
    cartao(s, { x, y: 1.15, w: 1.7, h: 3.35, nome: `Situação ${sits[i][1]}` });
    await circulo(s, sits[i][0], { x: x + 0.18, y: 1.33, d: 0.48, cor: C.accent5, nome: sits[i][1] });
    texto(s, sits[i][1], { x: x + 0.18, y: 1.95, w: 1.4, h: 0.55, fontSize: 13, bold: true });
    texto(s, fmt(sits[i][2]), { x: x + 0.18, y: 2.5, w: 1.4, h: 0.5, fontSize: 26, bold: true, color: C.text2, fontFace: THEME.headFontFace });
    texto(s, "docentes", { x: x + 0.18, y: 2.98, w: 1.4, h: 0.25, fontSize: 11, color: C.accent6 });
    texto(s, sits[i][3], { x: x + 0.18, y: 3.35, w: 1.4, h: 1.05, fontSize: 12 });
  }
  texto(s, "Fontes: ausencias, funcoes e cadastro de docentes · coordenação de curso, assessoria e substituição eventual não contam como direção/chefia", { x: 0.5, y: 4.65, w: 9, h: 0.4, fontSize: 11, color: C.accent6 });
  s.addNotes("Situações que mudam o que é justo cobrar. Licença e afastamento são medidos por semestre: a carga didática é dividida só pelos semestres em que a pessoa estava disponível. Cedido é o servidor emprestado a outro órgão, como a EBSERH; ele continua visível na busca, mas não entra na ordenação.");

  // 13 ---------------------------------------------------------------- critérios
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Metodologia" });
  s.addText("Critérios de classificação", { placeholder: "title" });
  const faixas = [[5, "85 a 100", "Excelência"], [4, "70 a 84,9", "Destaque"], [3, "50 a 69,9", "Ativo / Regular"], [2, "30 a 49,9", "Em Desenvolvimento"], [1, "0 a 29,9", "Em Desenvolvimento"]];
  texto(s, "Estrelas (pelo score final)", { x: 0.5, y: 1.15, w: 4.3, h: 0.3, fontSize: 14, bold: true });
  faixas.forEach(([n, faixa, rot], i) => {
    const y = 1.55 + i * 0.62;
    cartao(s, { x: 0.5, y, w: 4.3, h: 0.52, nome: `Faixa ${n} estrelas` });
    texto(s, [
      { text: "★".repeat(n), options: { color: C.text2 } },
      { text: "★".repeat(5 - n), options: { color: "C2C2C2" } },
    ], { x: 0.65, y, w: 1.4, h: 0.52, fontSize: 16, valign: "middle" });
    texto(s, faixa, { x: 2.05, y, w: 1.1, h: 0.52, fontSize: 13, bold: true, valign: "middle" });
    texto(s, rot, { x: 3.15, y, w: 1.6, h: 0.52, fontSize: 13, color: C.accent6, valign: "middle" });
  });
  texto(s, "Selos (não alteram a nota)", { x: 5.2, y: 1.15, w: 4.3, h: 0.3, fontSize: 14, bold: true });
  texto(s, [
    { text: "Destaque em Ensino, Pesquisa ou Extensão: nota ≥ 90", options: { bullet: true, breakLine: true, paraSpaceAfter: 5 } },
    { text: "Tripé Universitário: as três dimensões ≥ 60", options: { bullet: true, breakLine: true, paraSpaceAfter: 5 } },
    { text: "Formador de Cientistas: 5 ou mais orientações de IC", options: { bullet: true, breakLine: true, paraSpaceAfter: 5 } },
    { text: "Perfil Transparente: SIGAA completo e Lattes recente", options: { bullet: true } },
  ], { x: 5.2, y: 1.55, w: 4.3, h: 1.85, fontSize: 13 });
  cartao(s, { x: 5.2, y: 3.55, w: 4.3, h: 1.45, nome: "Também publicado" });
  texto(s, [
    { text: "Também publicado", options: { bold: true, breakLine: true, paraSpaceAfter: 4 } },
    { text: "Índice de confiança de 0 a 1 (quanta evidência sustenta a nota)", options: { bullet: true, breakLine: true } },
    { text: "Posição geral e no departamento; empates dividem a posição", options: { bullet: true } },
  ], { x: 5.4, y: 3.65, w: 3.95, h: 1.3, fontSize: 12 });
  s.addNotes("As faixas de estrelas seguem a especificação do projeto; a faixa abaixo de 50 foi dividida em duas (2 e 1 estrela). Selos destacam perfis sem mexer na nota. O índice de confiança avisa quando uma nota alta se apoia em pouca evidência.");

  // 14 ---------------------------------------------------------------- seção curadoria
  pres.addSection({ title: "Curadoria dos dados" });
  s = pres.addSlide({ masterName: "SECAO", sectionTitle: "Curadoria dos dados" });
  s.addText("03", { placeholder: "numero" });
  s.addText("Curadoria dos dados", { placeholder: "title" });
  s.addText("Como cada registro chega ao docente certo e o que fazemos com a dúvida", { placeholder: "resumo" });

  // 15 ---------------------------------------------------------------- camadas
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Curadoria dos dados" });
  s.addText("Curadoria em quatro camadas", { placeholder: "title" });
  const camadas = [
    [fa.FaRoute, "Automático", "Cascata de regras", "43.115 avaliações, 8.069 orientações de IC e 7.264 ações ligadas ao docente"],
    [fa.FaHourglassHalf, "Quarentena", "1.789 registros em dúvida", "993 são de pessoas fora do quadro (técnicos, aposentados, ex-substitutos): não pontuam, como esperado"],
    [fa.FaSearch, "SIGAA público", "965 candidatos conferidos", "38 confirmados = 50 registros vinculados; 859 descartados por serem outra pessoa"],
    [fa.FaClipboardCheck, "Revisão humana", "560 decisões na planilha", "48 com candidato plausível; cada decisão registra autor, data e motivo"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.5 + i * 2.32;
    cartao(s, { x, y: 1.15, w: 2.12, h: 3.2, nome: `Camada ${camadas[i][1]}` });
    await circulo(s, camadas[i][0], { x: x + 0.2, y: 1.33, d: 0.48, cor: i === 2 ? C.accent4 : C.text2, iconeHex: i === 2 ? "1B1B1B" : "FFFFFF", nome: camadas[i][1] });
    texto(s, `${i + 1}. ${camadas[i][1]}`, { x: x + 0.2, y: 1.95, w: 1.8, h: 0.3, fontSize: 14, bold: true });
    texto(s, camadas[i][2], { x: x + 0.2, y: 2.3, w: 1.8, h: 0.55, fontSize: 13, bold: true, color: C.text2 });
    texto(s, camadas[i][3], { x: x + 0.2, y: 2.9, w: 1.8, h: 1.4, fontSize: 12, color: C.accent6 });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.15, y: 2.6, w: 0.15, h: 0.22, fill: { color: C.accent6 }, line: { color: C.accent6, width: 0 }, objectName: `Seta curadoria ${i + 1}` });
  }
  texto(s, "Atribuir produção à pessoa errada é pior do que não atribuir.", { x: 0.5, y: 4.55, w: 9, h: 0.4, fontSize: 16, italic: true, bold: true, color: C.text2 });
  s.addNotes("A curadoria vai do automático ao humano. A camada 3 é a mais forte: a página pública de cada candidato no SIGAA lista as ações, os projetos e as disciplinas dele; se os registros pendentes aparecem lá, o vínculo está confirmado pelo próprio sistema oficial. O que sobra vai para uma planilha de revisão com fórmulas de conferência, e a decisão humana sempre prevalece.");

  // 16 ---------------------------------------------------------------- descobertas
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Curadoria dos dados" });
  s.addText("O que os dados revelaram", { placeholder: "title" });
  const achados = [
    ["“qtd_discentes” é o tamanho da turma", "O portal não publica quantos responderam: o amortecimento usa o tamanho da turma"],
    ["Uma linha por unidade avaliativa", "Contar linhas inflava as turmas 2,7×: contamos alunos distintos"],
    ["Projetos sem coordenador (99,7%)", "A pesquisa usa a contagem de projetos por pesquisador"],
    ["Departamentos ausentes do cadastro", "Reconstruídos pela hierarquia das subunidades"],
  ];
  achados.forEach(([t, d], i) => {
    const x = 0.5 + (i % 2) * 2.95, y = 1.15 + Math.floor(i / 2) * 1.85;
    cartao(s, { x, y, w: 2.8, h: 1.7, nome: `Achado ${i + 1}` });
    texto(s, t, { x: x + 0.2, y: y + 0.18, w: 2.4, h: 0.6, fontSize: 14, bold: true });
    texto(s, d, { x: x + 0.2, y: y + 0.85, w: 2.4, h: 0.75, fontSize: 12, color: C.accent6 });
  });
  texto(s, "Registros ligados ao docente", { x: 6.6, y: 1.15, w: 2.9, h: 0.3, fontSize: 14, bold: true });
  const taxas = [["81,6%", "das avaliações discentes"], ["95,7%", "das orientações de IC"], ["69,3%", "das ações de extensão"], ["99,9%", "dos perfis do SIGAA"]];
  taxas.forEach(([n, r], i) => {
    const y = 1.55 + i * 0.85;
    texto(s, n, { x: 6.6, y, w: 1.5, h: 0.5, fontSize: 24, bold: true, color: C.text2, fontFace: THEME.headFontFace, valign: "middle" });
    texto(s, r, { x: 8.1, y, w: 1.45, h: 0.5, fontSize: 12, color: C.accent6, valign: "middle" });
  });
  s.addNotes("Perfilar os dados reais antes de calcular mudou a metodologia em vários pontos; todos estão documentados. Os percentuais de vínculo não chegam a 100% por um bom motivo: o restante é de pessoas fora do quadro, como substitutos, aposentados e técnicos que coordenam extensão.");

  // 17 ---------------------------------------------------------------- vídeo
  s = pres.addSlide({ masterName: "VIDEO", sectionTitle: "Curadoria dos dados" });
  s.addText("Demonstração do sistema", { placeholder: "title" });
  s.addNotes("Espaço para o vídeo demonstrativo. Para inserir: clique no ícone de vídeo no centro do quadro (ou Inserir > Vídeo) e escolha o arquivo; ele ocupa a área reservada. Sugestão de roteiro: filtro por centro e etiqueta, abertura do modal 'Como essa nota foi calculada' e a página de metodologia.");

  // 18 ---------------------------------------------------------------- resultados
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Curadoria dos dados" });
  s.addText("Resultados do ciclo 2025.2", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Docentes", labels: ["5 estrelas", "4 estrelas", "3 estrelas", "2 estrelas", "1 estrela"], values: [39, 287, 743, 768, 554] }], {
    x: 0.4, y: 1.1, w: 5.4, h: 3.9, barDir: "bar", catAxisOrientation: "maxMin",
    chartColors: [ESCURO], barGapWidthPct: 60,
    showTitle: true, title: "Docentes por faixa de estrelas", titleFontSize: 14, titleColor: ESCURO, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: ESCURO, dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 12, catAxisLabelColor: "5F6B7A", catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, catAxisLineShow: false,
    showLegend: false,
  });
  const res = [["2.391", "docentes ranqueados"], ["47,3", "mediana do score"], ["13,6%", "com 4 ou 5 estrelas"]];
  res.forEach(([n, r], i) => {
    texto(s, n, { x: 6.2, y: 1.15 + i * 0.85, w: 3.3, h: 0.5, fontSize: 28, bold: true, color: C.text2, fontFace: THEME.headFontFace });
    texto(s, r, { x: 6.2, y: 1.62 + i * 0.85, w: 3.3, h: 0.3, fontSize: 12, color: C.accent6 });
  });
  texto(s, "Média por dimensão", { x: 6.2, y: 3.75, w: 3.3, h: 0.3, fontSize: 13, bold: true });
  [["ensino", 56], ["pesquisa", 38], ["extensao", 37], ["digital", 51]].forEach(([d, v], i) => {
    const x = 6.2 + (i % 2) * 1.65, y = 4.12 + Math.floor(i / 2) * 0.4;
    s.addShape(pres.shapes.OVAL, { x, y: y + 0.08, w: 0.16, h: 0.16, fill: { color: DIM[d].cor }, line: { color: DIM[d].cor, width: 0 }, objectName: `Ponto ${DIM[d].nome}` });
    texto(s, `${DIM[d].nome} ${v}`, { x: x + 0.24, y, w: 1.4, h: 0.32, fontSize: 12, valign: "middle" });
  });
  s.addNotes("A distribuição é exigente: só 13,6% ficam com 4 ou 5 estrelas, porque as notas são relativas ao departamento. A pesquisa e a extensão têm médias menores porque muitos docentes não coordenam projetos ou ações na janela.");

  // 19 ---------------------------------------------------------------- limitações
  s = pres.addSlide({ masterName: "CONTEUDO", sectionTitle: "Curadoria dos dados" });
  s.addText("Limitações e próximos passos", { placeholder: "title" });
  const colunas = [
    [fa.FaExclamationTriangle, "Limitações conhecidas", C.accent2, [
      "Só o que está em dados abertos: publicações e pós-graduação param em 2020",
      "Extensão credita apenas o coordenador",
      "Ensino básico (NEI, escolas) pode faltar no dataset de turmas: 146 docentes com Ensino 0",
      "Notas relativas mudam quando colegas mudam",
    ]],
    [fa.FaFlagCheckered, "Próximos passos", C.accent3, [
      "Revisar as 48 pendências que ainda têm candidato",
      "Definir o tratamento do ensino básico",
      "Pedir à UFRN a publicação do número de respondentes",
      "Repositório do grupo e publicação do site",
    ]],
  ];
  for (let i = 0; i < 2; i++) {
    const [Ic, titulo, cor, itens] = colunas[i];
    const x = 0.5 + i * 4.6;
    cartao(s, { x, y: 1.15, w: 4.4, h: 3.85, nome: titulo });
    await circulo(s, Ic, { x: x + 0.25, y: 1.35, d: 0.48, cor, iconeHex: i === 1 ? "1B1B1B" : "FFFFFF", nome: titulo });
    texto(s, titulo, { x: x + 0.88, y: 1.45, w: 3.3, h: 0.32, fontSize: 16, bold: true });
    texto(s, itens.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < itens.length - 1, paraSpaceAfter: 8 } })),
      { x: x + 0.3, y: 2.05, w: 3.9, h: 2.8, fontSize: 14 });
  }
  s.addNotes("As limitações estão publicadas na própria página de metodologia do site. O ponto mais sensível é o ensino básico: parte da docência do Núcleo de Educação da Infância e das escolas pode não estar no dataset de turmas, e o grupo precisa decidir como tratar esses casos.");

  // 20 ---------------------------------------------------------------- encerramento
  pres.addSection({ title: "Encerramento" });
  s = pres.addSlide({ masterName: "ENCERRAMENTO", sectionTitle: "Encerramento" });
  s.addText("Toda nota pode ser aberta e refeita", { placeholder: "title" });
  s.addText("Ranking dos Docentes da UFRN · projeto independente baseado em dados abertos\nObrigado!", { placeholder: "corpo" });
  for (let i = 0; i < dims.length; i++) {
    await circulo(s, dims[i].icone, { x: 0.6 + i * 0.75, y: 4.3, d: 0.5, cor: dims[i].cor, iconeHex: i >= 2 ? "1B1B1B" : "FFFFFF", nome: dims[i].nome });
  }
  s.addNotes("Encerramento: o diferencial do projeto é a transparência. Cada nota tem a decomposição publicada, os dados são oficiais e o código e as decisões de curadoria ficam registrados.");

  await pres.writeFile({ fileName: SAIDA });
  await applyTheme(SAIDA, THEME);
  console.log("gerado:", SAIDA);
}

montar().catch((e) => { console.error(e); process.exit(1); });
