"""Parâmetros da metodologia v1.0.0.

Tudo que altera a nota de alguém mora aqui (e é espelhado em dw.dim_metodologia,
dw.dim_indicador, dw.dim_faixa_classificacao e dw.dim_selo). Mudou um número?
Suba a versão.
"""
from __future__ import annotations

from dataclasses import dataclass, field

VERSAO_METODOLOGIA = "1.1.0"
ID_INSTITUICAO = 605  # UFRN em dados.ufrn.br/unidades

DIMENSOES = ("ENSINO", "PESQUISA", "EXTENSAO", "DIGITAL")


@dataclass(frozen=True)
class Metodologia:
    versao: str = VERSAO_METODOLOGIA
    pesos: dict = field(default_factory=lambda: {
        "ENSINO": 0.35, "PESQUISA": 0.30, "EXTENSAO": 0.20, "DIGITAL": 0.15,
    })
    # Amortecimento bayesiano: o prior vale k "discentes fictícios".
    k_prior: float = 10.0
    # Turmas com taxa de resposta abaixo disso têm a evidência reduzida proporcionalmente.
    # INATIVO hoje: o portal não publica o nº de respondentes (só o tamanho da turma).
    taxa_resposta_referencia: float = 0.5
    # Mínimo de discentes numa célula (grupo x período) para usar a média do grupo
    # como prior; abaixo disso usa a média institucional do período.
    min_respondentes_prior: int = 30
    min_docentes_grupo: int = 5
    winsor_inferior: float = 0.05
    winsor_superior: float = 0.95
    janela_anos: int = 3
    # Semestre conta como indisponível se o docente esteve afastado >= esta fração dele.
    fracao_semestre_indisponivel: float = 0.5
    # Designação de gestão precisa cobrir ao menos isso (dias) da janela para gerar a flag.
    dias_minimos_gestao: int = 180
    # Bônus fixo, em pontos, para quem exerceu direção/chefia (score + bônus, teto 100).
    bonus_gestao: float = 5.0
    anos_ingresso_recente: int = 2
    # Lattes: 1.0 se atualizado há <= meses_lattes_pleno; decai linearmente até 0 em meses_lattes_zero.
    meses_lattes_pleno: int = 6
    meses_lattes_zero: int = 24
    publicada_em: str = "2026-12-01"  # v1.1.0: gestão = só direção/chefia + bônus de 5 pontos


METODOLOGIA = Metodologia()

# (estrelas, rótulo, mínimo inclusivo, máximo exclusivo) — 100 cai na faixa de 5 estrelas.
FAIXAS = [
    (5, "Excelência", 85.0, 100.01),
    (4, "Destaque", 70.0, 85.0),
    (3, "Ativo / Regular", 50.0, 70.0),
    (2, "Em Desenvolvimento", 30.0, 50.0),
    (1, "Em Desenvolvimento", 0.0, 30.0),
]


@dataclass(frozen=True)
class Indicador:
    sk: int
    codigo: str
    dimensao: str
    nome: str
    descricao: str
    peso_na_dimensao: float
    dataset_fonte: str
    transformacao: str  # LINEAR | LOG1P | FRACAO


INDICADORES = [
    Indicador(1, "ENS_AVAL", "ENSINO", "Avaliação discente (amortecida)",
              "Média de 'postura profissional' e 'atuação profissional' dadas pelos discentes, "
              "por turma, puxada para a média do departamento quanto menor a turma (o portal "
              "não publica quantos responderam). A autoavaliação do aluno não entra.",
              0.70, "avaliacoes-de-docencia + matriculas-componentes", "LINEAR"),
    Indicador(2, "ENS_CARGA", "ENSINO", "Carga horária didática",
              "Carga horária dedicada a turmas por semestre em que o docente esteve disponível "
              "(semestres de afastamento/licença não entram na divisão). Não se aplica a "
              "docentes em direção ou chefia.",
              0.30, "turmas", "LINEAR"),
    Indicador(3, "PESQ_PROJETOS", "PESQUISA", "Projetos de pesquisa",
              "Projetos de pesquisa em que atua (internos + externos), com a coordenação "
              "contando em dobro.",
              0.45, "pesquisadores", "LOG1P"),
    Indicador(4, "PESQ_IC", "PESQUISA", "Orientações de Iniciação Científica",
              "Bolsistas e voluntários de IC orientados com início dentro da janela.",
              0.40, "bolsistas-de-iniciacao-cientifica", "LOG1P"),
    Indicador(5, "PESQ_GRUPO", "PESQUISA", "Liderança de grupo de pesquisa",
              "Coordena ao menos um grupo de pesquisa consolidado.",
              0.15, "grupos-de-pesquisa", "LINEAR"),
    Indicador(6, "EXT_ACOES", "EXTENSAO", "Ações de extensão coordenadas",
              "Ações aprovadas/executadas na janela, ponderadas pelo tipo: Programa (ação "
              "integrada) = 3, Projeto = 2, Curso/Evento/Produto/Serviço = 1.",
              0.70, "atividades-de-extensao", "LOG1P"),
    Indicador(7, "EXT_DISCENTES", "EXTENSAO", "Discentes envolvidos na extensão",
              "Total de discentes envolvidos nas ações coordenadas.",
              0.30, "atividades-de-extensao", "LOG1P"),
    Indicador(8, "DIG_PERFIL", "DIGITAL", "Perfil público no SIGAA",
              "Fração preenchida de 5 campos públicos: descrição, formação/atuação, áreas "
              "de interesse, link do Lattes e formação acadêmica cadastrada.",
              0.45, "sigaa.ufrn.br/public/docente", "FRACAO"),
    Indicador(9, "DIG_LATTES", "DIGITAL", "Lattes atualizado",
              "1 se o Lattes foi atualizado há até 6 meses, caindo linearmente até 0 "
              "aos 24 meses; 0 sem Lattes vinculado.",
              0.45, "sigaa.ufrn.br/public/docente", "FRACAO"),
    Indicador(10, "DIG_CANAIS", "DIGITAL", "Canais públicos declarados",
              "Declara no SIGAA/Lattes ao menos um canal público (GitHub, YouTube ou "
              "página pessoal). Não mede popularidade.",
              0.10, "sigaa.ufrn.br/public/docente", "LINEAR"),
]
INDICADOR_POR_CODIGO = {i.codigo: i for i in INDICADORES}

SELOS = [
    (1, "DESTAQUE_ENSINO", "Destaque em Ensino",
     "Nota de Ensino >= 90 com ao menos 30 discentes nas turmas avaliadas.", "book"),
    (2, "DESTAQUE_PESQUISA", "Destaque em Pesquisa", "Nota de Pesquisa >= 90.", "flask"),
    (3, "DESTAQUE_EXTENSAO", "Destaque em Extensão", "Nota de Extensão >= 90.", "handshake"),
    (4, "TRIPE_UNIVERSITARIO", "Tripé Universitário",
     "Ensino, Pesquisa e Extensão, todas >= 60 (indissociabilidade).", "triangle"),
    (5, "FORMADOR_CIENTISTAS", "Formador de Cientistas",
     ">= 5 orientações de Iniciação Científica na janela.", "graduation-cap"),
    (6, "PERFIL_TRANSPARENTE", "Perfil Transparente",
     "Perfil SIGAA 100% preenchido e Lattes atualizado há até 6 meses.", "eye"),
    (7, "INGRESSO_RECENTE", "Ingresso Recente",
     "Admitido há menos de 2 anos: histórico ainda curto.", "sprout"),
    (8, "GESTAO", "Direção/Chefia",
     "Exerceu direção ou chefia por >= 180 dias na janela: carga didática não é cobrada e o "
     "score recebe +5 pontos (teto 100).", "briefcase"),
]

# ---------------------------------------------------------------------------
# Universo e regras de negócio derivadas do perfilamento dos dados reais
# ---------------------------------------------------------------------------
# Quadro permanente. Substitutos, temporários e visitantes ficam fora do ranking.
VINCULOS_QUADRO = {
    "ATIVO PERMANENTE", "EXERCICIO PROVISORIO", "EXCEDENTE DE LOTACAO",
    "COLABORADOR PCCTAE E MAGISTERIO FEDERAL", "CEDIDO",
}
CATEGORIAS_EXCLUIDAS_REGEX = r"SUBSTITUTO|TEMPORARIO|VISITANTE"

# tipo_ausencia (normalizado, sem acento) -> motivo de indisponibilidade
AUSENCIA_CAPACITACAO_REGEX = (
    r"DOUTORADO|MESTRADO|CAPACITA|ESTUDO OU MISSAO|MISSAO EXTERIOR|MISSAO NO EXTERIOR"
)
AUSENCIA_LICENCA_REGEX = (
    r"^(?:LICENCA|LIC\.|PRORROGACAO LIC).*(?:GESTANTE|ADOTANTE|PATERNIDADE|SAUDE)"
)
AUSENCIA_CESSAO_REGEX = r"CESSAO|REQUISICAO|MANDATO ELETIVO|MANDATO CLASSISTA"

# Gestão = DIREÇÃO ou CHEFIA (v1.1.0). Duas condições:
# 1) sigla de cargo de direção / função gratificada / função comissionada. Ficam fora
#    FUC/FCC (coordenação de curso) e FSR (substituição eventual);
# 2) atividade de direção ou chefia (coordenação, assessoria e "não informada" ficam fora).
FUNCAO_GESTAO_REGEX = r"^(?:CD|FG|FC)-"
FUNCAO_DIRECAO_CHEFIA_REGEX = (
    r"\b(?:REITOR|DIRETOR|CHEFE|SUPERINTENDENTE|PREFEITO|CORREGEDOR|OUVIDOR|AUDITOR)\b|^SECRETARIO$"
)

# Situações de extensão que comprovam execução.
EXTENSAO_SITUACOES_VALIDAS = {
    "CONCLUIDA", "EM EXECUCAO", "APROVADO SEM RECURSOS", "APROVADO COM RECURSOS",
    "PENDENTE DE RELATORIO", "RECONSIDERACAO APROVADA", "REGISTRO APROVADO",
}
EXTENSAO_PESO_TIPO = {"PROGRAMA": 3, "PROJETO": 2}  # demais tipos = 1

# Matrículas que não contam como "aptas a avaliar".
MATRICULA_STATUS_EXCLUIDOS = {
    "INDEFERIDO", "CANCELADO", "EXCLUIDA", "AGUARDANDO DEFERIMENTO", "EM ESPERA",
    "TRANSFERIDO", "TRANCADO", "DISPENSADO",
}

# Confiança mínima de vínculo para um registro pontuar.
CONFIANCA_MINIMA = 0.85
