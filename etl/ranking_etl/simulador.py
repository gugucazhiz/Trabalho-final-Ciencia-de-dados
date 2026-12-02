"""Gera um dados.ufrn.br sintético, com os MESMOS cabeçalhos dos CSVs reais.

Serve para testes e desenvolvimento offline. Todas as pessoas são fictícias.
Casos difíceis plantados de propósito (ver CENARIOS) para exercitar cada regra
do pipeline; os testes verificam que cada um é tratado como documentado.
"""
from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .fontes import Insumos, sha256

PERIODOS = [20231, 20232, 20241, 20242, 20251, 20252]
SEED = 20261201

H = {
    "docentes": "siape;nome;sexo;formacao;tipo_jornada_trabalho;vinculo;categoria;classe_funcional;id_unidade_lotacao;lotacao;admissao",
    "servidores": "siape;nome;sexo;categoria;cargo;tipo_jornada_trabalho;tipo_regime_juridico;situacao_servidor;classe_funcional;id_unidade;unidade;admissao;data_desligamento;formacao",
    "unidades": "id_unidade;codigo;nome_unidade;sigla;email;telefones;municipio;id_unidade_gestora;unidade_gestora;id_unidade_responsavel;unidade_responsavel;hierarquia;data_criacao;data_extincao;classificacao_unidade;nivel_organizacional;ambiente_organizacional_unidade;tipo_unidade_organizacional;area_atuacao_unidade",
    "unidades_academicas": "id_unidade;nome;sigla;sigla_academica;id_unidade_responsavel;unidade_responsavel;id_unidade_gestora;unidade_gestora;id_gestora_academica;unidade_gestora_academica;tipo_organizacional;tipo_academica",
    "avaliacoes": "id_docente;nome_docente;id_turma;ano;periodo;qtd_discentes;postura_profissional_media;postura_profissional_DP;atuacao_profissional_media;atuacao_profissional_DP;autoavaliacao_aluno_media;autoavaliacao_aluno_DP",
    "turmas": "id_turma;codigo_turma;siape;matricula_docente_externo;observacao;id_componente_curricular;ch_dedicada_periodo;nivel_ensino;campus_turma;local;ano;periodo;data_inicio;data_fim;descricao_horario;total_solicitacoes;capacidade_aluno;tipo;distancia;data_consolidacao;agrupadora;id_turma_agrupadora;qtd_aulas_lancadas;situacao_turma;convenio;modalidade_participantes",
    "matriculas": "id_turma;discente;id_curso;unidade;nota;reposicao;faltas_unidade;media_final;numero_total_faltas;descricao",
    "pesquisadores": "id_servidor;nome;id_unidade;unidade;id_centro;centro;coordenador;internos;externos",
    "bolsistas": "id_discente;matricula;discente;titulo;codigo_projeto;id_projeto_pesquisa;ano;id_orientador;orientador;categoria;tipo_de_bolsa;linha_pesquisa;id_grupo_pesquisa;grupo_pesquisa;cota;inicio;fim;id_unidade;unidade;status",
    "grupos": "id_grupo_pesquisa;codigo;base_pesquisa;home_page;id_coordenador;coordenador;area_conhecimento_cnpq;situacao",
    "projetos_ensino": "titulo;tipo_projeto;data_inicio;data_fim;siape;id_coordenador;coordenador;docentes_envolvidos;monitores;ids_disciplinas_envolvidas",
    "extensao": "id_atividade;tipo_atividade;titulo;ano_projeto;data_inicio;data_fim;localizacao;municipio;bairro;id_unidade;unidade;coordenador;area_tematica;area_conhecimento_cnpq;situacao;tipo_projeto;forma_projeto;numero_edital;edital;bolsas_edital;bolsas_solicitadas;bolsas_concedidas;publico_interno;publico_alvo_interno;publico_externo;publico_alvo_externo;quantidade_discentes;objetivos_desenvolvimento_sustentavel",
    "ausencias": "siape;nome;id_lotacao;lotacao;inicio;fim;tipo_ausencia",
    "funcoes": "siape;nome;situacao_servidor;id_lotacao;lotacao;sigla;inicio;fim;id_unidade_designacao;unidade_designacao;atividade;observacoes",
}

# id, nome, sigla, pai, tipo_academica (None = não é unidade acadêmica), docentes
UNIDADES = [
    (605, "UNIVERSIDADE FEDERAL DO RIO GRANDE DO NORTE", "UFRN", None, None, 0),
    (441, "CENTRO DE CIÊNCIAS DA SAÚDE", "CCS", 605, "CENTRO", 0),
    (1482, "CENTRO DE ENSINO SUPERIOR DO SERIDÓ", "CERES", 605, "CENTRO", 0),
    (6069, "INSTITUTO METRÓPOLE DIGITAL", "IMD", 605, "UNIDADE ACADEMICA ESPECIALIZADA", 14),
    (193, "DEPARTAMENTO DE PEDIATRIA", "DPED", 441, None, 12),
    (182, "DEPARTAMENTO DE BIOQUÍMICA", "DBQ", 441, None, 13),
    (234, "CERES - DEPARTAMENTO DE GEOGRAFIA", "DGC", 1482, None, 10),
    (5486, "CERES - DEPARTAMENTO DE HISTÓRIA", "DHC", 1482, None, 3),  # pequeno -> CENTRO
    (9, "DAP/PROGESP - DIRETORIA DE ADMINISTRACAO DE PESSOAL", "DAP", 605, None, 0),
]

PRIMEIROS = ["ANA", "BRUNO", "CARLA", "DIEGO", "ELISA", "FABIO", "GABRIELA", "HUGO", "ISABEL",
             "JOAO", "KARINA", "LUCAS", "MARINA", "NATALIA", "OTAVIO", "PAULA", "RAFAEL", "SABRINA",
             "TIAGO", "VANESSA", "WAGNER", "YARA", "ALICE", "CAIO", "DENISE", "EDUARDO", "FLAVIA"]
MEIOS = ["MARIA", "LUIZA", "HENRIQUE", "CRISTINA", "AUGUSTO", "BEATRIZ", "VICTOR", "HELENA", "", ""]
SOBRENOMES = ["ALMEIDA", "BEZERRA", "CAVALCANTI", "DANTAS", "FERNANDES", "GURGEL", "MEDEIROS",
              "NOBREGA", "OLIVEIRA", "PINHEIRO", "QUEIROZ", "ROCHA", "SALDANHA", "TAVARES", "VIEIRA",
              "XAVIER", "ARAUJO", "BARRETO", "COSTA", "DUARTE", "FARIAS", "GALVAO", "LIRA", "MACEDO"]

CENARIOS = {
    "homonimo_a": "JOSE CARLOS DA SILVA",          # docente em Pediatria (CCS)
    "homonimo_b": "JOSE CARLOS DA SILVA",          # docente em Geografia (CERES)
    "homonimo_tae": "MARIA DAS GRACAS SOUZA",      # docente no IMD + TAE homônima no DAP
    "acento": "JOSE ANTONIO DE MEDEIROS",          # extensão grafada 'José  Antônio de Medeiros'
    "sufixo_base": "RAIMUNDO NONATO BEZERRA",
    "sufixo_junior": "RAIMUNDO NONATO BEZERRA JUNIOR",
    "afastado": "AFASTADA DOUTORADO SIMULADA",
    "gestao": "DIRETOR CENTRO SIMULADO",
    "gestante": "LICENCA GESTANTE SIMULADA",
    "cedido": "CEDIDO EBSERH SIMULADO",
    "substituto": "SUBSTITUTO TEMPORARIO SIMULADO",
    "nome_mudou": "CAROLINA PEREIRA LIMA",          # avaliações ainda com nome antigo
    "outlier_ic": "OUTLIER ORIENTADOR SIMULADO",
    "sem_digital": "SEM PERFIL DIGITAL SIMULADO",
}


def _escrever(raiz: Path, pasta: str, arquivo: str, cab: str, linhas: list[dict]) -> Path:
    caminho = raiz / pasta / arquivo
    caminho.parent.mkdir(parents=True, exist_ok=True)
    cols = cab.split(";")
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_ALL)
        w.writerow(cols)
        for l in linhas:
            w.writerow(["" if l.get(c) is None else l.get(c) for c in cols])
    return caminho


def _dt(d: date) -> str:
    return d.strftime("%Y/%m/%d 00:00:00.000")


def gerar(raiz: Path, seed: int = SEED) -> tuple[Insumos, list[int], pd.DataFrame]:
    rng = np.random.default_rng(seed)
    raiz = Path(raiz)
    nome_u = {u[0]: u[1] for u in UNIDADES}

    # ------------------------------------------------------------------ pessoas
    usados: set[str] = set()

    def nome_aleatorio() -> str:
        while True:
            n = " ".join(x for x in [rng.choice(PRIMEIROS), rng.choice(MEIOS),
                                     rng.choice(SOBRENOMES), rng.choice(SOBRENOMES)] if x)
            if n not in usados and n not in CENARIOS.values():
                usados.add(n)
                return n

    docentes = []
    siape_seq = iter(range(1_100_001, 1_200_000))
    especiais = {  # cenário -> unidade de lotação
        "homonimo_a": 193, "homonimo_b": 234, "homonimo_tae": 6069, "acento": 182,
        "sufixo_base": 234, "sufixo_junior": 182, "afastado": 193, "gestao": 182,
        "gestante": 6069, "cedido": 193, "nome_mudou": 6069, "outlier_ic": 182,
        "sem_digital": 234, "substituto": 193,
    }
    for uid, *_resto, n in [(u[0], u[5]) for u in UNIDADES]:
        for _ in range(n):
            docentes.append(dict(nome=nome_aleatorio(), uid=uid, cenario=None))
    for cen, uid in especiais.items():
        docentes.append(dict(nome=CENARIOS[cen], uid=uid, cenario=cen))
    for i, d in enumerate(docentes):
        d["siape"] = str(next(siape_seq))
        d["id_docente"] = str(20_000 + i * 7)
        d["id_servidor"] = str(5_750_000 + i * 13)
        d["qualidade"] = float(np.clip(rng.normal(8.4, 0.55), 6.0, 9.9))
        d["pesquisa"] = float(rng.gamma(1.5, 1.2))
        d["extensao"] = float(rng.gamma(1.3, 0.9))
        d["admissao"] = date(int(rng.integers(1995, 2022)), int(rng.integers(1, 13)), 1)
    por_cen = {d["cenario"]: d for d in docentes if d["cenario"]}
    por_cen["gestante"]["admissao"] = date(2025, 3, 1)      # também ingresso recente
    por_cen["outlier_ic"]["pesquisa"] = 9.0

    linhas_doc, linhas_serv = [], []
    for d in docentes:
        sub = d["cenario"] == "substituto"
        vinc = "Cedido" if d["cenario"] == "cedido" else ("Professor Substituto" if sub else "Ativo Permanente")
        cat = "PROFESSOR DO MAGISTERIO SUPERIOR - SUBSTITUTO" if sub else "PROFESSOR DO MAGISTERIO SUPERIOR"
        linhas_doc.append(dict(siape=d["siape"], nome=d["nome"], sexo=rng.choice(["F", "M"]),
                               formacao=rng.choice(["DOUTORADO"] * 4 + ["MESTRADO"]),
                               tipo_jornada_trabalho="Dedicação exclusiva           ", vinculo=vinc,
                               categoria=cat, classe_funcional="Classe C   ", id_unidade_lotacao=d["uid"],
                               lotacao=nome_u[d["uid"]], admissao=_dt(d["admissao"])))
        linhas_serv.append(dict(siape=d["siape"], nome=d["nome"], categoria="Docente",
                                situacao_servidor="Ativo", id_unidade=d["uid"], unidade=nome_u[d["uid"]]))
    # TAE homônima de uma docente; e um docente aposentado (fora do cadastro de docentes)
    linhas_serv.append(dict(siape="2900001", nome=CENARIOS["homonimo_tae"], categoria="Técnico Administrativo",
                            situacao_servidor="Ativo", id_unidade=9, unidade=nome_u[9]))
    aposentado = dict(siape="2900002", nome="HELIO APOSENTADO SIMULADO", id_docente="99999",
                      uid=193, qualidade=8.0, cenario="aposentado")
    linhas_serv.append(dict(siape=aposentado["siape"], nome=aposentado["nome"], categoria="Docente",
                            situacao_servidor="Aposentado", id_unidade=193, unidade=nome_u[193]))

    # ------------------------------------------------------------------ unidades
    pai = {u[0]: u[3] for u in UNIDADES}

    def hierarquia(uid):
        cam = [uid]
        while pai.get(cam[-1]):
            cam.append(pai[cam[-1]])
        return "." + ".".join(str(x) for x in reversed(cam)) + "."

    linhas_un = [dict(id_unidade=u[0], codigo=str(1000 + u[0]), nome_unidade=u[1], sigla=u[2],
                      municipio="CAICO" if u[3] == 1482 or u[0] == 1482 else "NATAL",
                      hierarquia=hierarquia(u[0]), tipo_unidade_organizacional="DEPARTAMENTO"
                      if u[4] is None and u[0] not in (605, 9) else "UNIDADE")
                 for u in UNIDADES]
    linhas_ac = [dict(id_unidade=u[0], nome=u[1], sigla=u[2], tipo_academica=u[4])
                 for u in UNIDADES if u[4]]

    # ------------------------------------------------------------------ ensino
    sem_turma = {"afastado", "gestao", "cedido"}
    turmas = {p: [] for p in PERIODOS}
    matriculas = {p: [] for p in PERIODOS}
    avaliacoes = []
    id_turma = iter(range(57_000_001, 58_000_000))
    discente = iter(range(1, 10_000_000))

    def criar_turma(p, profs, n_mat, tamanho_resp=None, nota_fixa=None):
        t = str(next(id_turma))
        ano, per = divmod(p, 10)
        for prof in profs:
            turmas[p].append(dict(id_turma=t, codigo_turma="01", siape=prof["siape"],
                                  id_componente_curricular=str(60_000 + int(rng.integers(0, 500))),
                                  ch_dedicada_periodo=int(rng.choice([30, 60, 60, 90])) // len(profs),
                                  nivel_ensino="GRADUAÇÃO", ano=ano, periodo=per, capacidade_aluno=60,
                                  tipo="REGULAR", distancia="false", agrupadora="false",
                                  situacao_turma="CONSOLIDADA", modalidade_participantes="Presencial"))
        status = rng.choice(["APROVADO"] * 8 + ["REPROVADO", "CANCELADO", "TRANCADO"], size=n_mat)
        for s in status:  # como no portal: uma linha por unidade avaliativa
            aluno = f"{next(discente):032x}"
            for unidade in (1, 2, 3):
                matriculas[p].append(dict(id_turma=t, discente=aluno, unidade=unidade, descricao=s))
        aptos = int(sum(s not in ("CANCELADO", "TRANCADO") for s in status))
        for prof in profs:
            if rng.random() > 0.9 and tamanho_resp is None:
                continue  # turma sem avaliação respondida
            resp = tamanho_resp if tamanho_resp is not None else aptos  # = tamanho da turma
            if resp == 0:
                continue
            q = nota_fixa if nota_fixa is not None else prof["qualidade"]
            nome_av = "CAROLINA PEREIRA SANTOS" if prof.get("cenario") == "nome_mudou" else prof["nome"]
            avaliacoes.append(dict(
                id_docente=prof["id_docente"], nome_docente=nome_av, id_turma=t, ano=ano, periodo=per,
                qtd_discentes=resp,
                postura_profissional_media=f"{np.clip(q + rng.normal(0.2, 0.3), 0, 10):.2f}",
                postura_profissional_DP=f"{rng.uniform(0.8, 2):.2f}",
                atuacao_profissional_media=f"{np.clip(q + rng.normal(-0.2, 0.3), 0, 10):.2f}",
                atuacao_profissional_DP=f"{rng.uniform(0.8, 2.5):.2f}",
                autoavaliacao_aluno_media=f"{rng.uniform(6.5, 8.5):.2f}",
                autoavaliacao_aluno_DP=f"{rng.uniform(1, 2.5):.2f}"))

    for p in PERIODOS:
        for d in docentes:
            if d["cenario"] in sem_turma:
                continue
            if d["cenario"] == "gestante" and p == 20242:
                continue  # semestre de licença
            n = 1 if d["cenario"] == "nome_mudou" else int(rng.choice([1, 2, 2, 3]))
            for _ in range(n):
                criar_turma(p, [d], int(rng.integers(15, 55)))
        # turma compartilhada por dois docentes de Bioquímica
        dbq = [d for d in docentes if d["uid"] == 182 and not d["cenario"]][:2]
        criar_turma(p, dbq, 40)
        # aposentado ainda aparece em turmas antigas
        if p in (20231, 20232):
            criar_turma(p, [aposentado], 30)
    # turma minúscula (2 alunos) com nota 10 -> deve ser fortemente amortecida
    alvo_baixa = [d for d in docentes if d["uid"] == 193 and not d["cenario"]][0]
    criar_turma(20251, [alvo_baixa], 2, tamanho_resp=2, nota_fixa=10.0)

    # ------------------------------------------------------------------ pesquisa
    pesq, bols, grupos, proj_ens = [], [], [], []
    centro = {193: 441, 182: 441, 234: 1482, 5486: 1482, 6069: 6069}
    for i, d in enumerate(docentes):
        if d["cenario"] in ("substituto",) or rng.random() < 0.15:
            continue
        coord = int(rng.poisson(d["pesquisa"] * 0.6))
        pesq.append(dict(id_servidor=d["id_servidor"], nome=d["nome"], id_unidade=d["uid"],
                         unidade=nome_u[d["uid"]], id_centro=centro[d["uid"]],
                         centro=nome_u[centro[d["uid"]]], coordenador=coord,
                         internos=coord + int(rng.poisson(d["pesquisa"])), externos=int(rng.poisson(0.5))))
        n_ic = 40 if d["cenario"] == "outlier_ic" else int(rng.poisson(d["pesquisa"]))
        for k in range(n_ic):
            ini = date(int(rng.integers(2021, 2026)), 8, 1)
            bols.append(dict(id_discente=str(700_000 + len(bols)), discente=f"BOLSISTA {len(bols)}",
                             id_projeto_pesquisa=str(129_000_000 + i), ano=ini.year,
                             id_orientador=d["id_servidor"], orientador=d["nome"],
                             categoria="Iniciação Científica (IC)", tipo_de_bolsa="REMUNERADA",
                             cota=f"PIBIC {ini.year}-{ini.year + 1}", inicio=_dt(ini),
                             fim=_dt(ini + timedelta(days=364)), id_unidade=d["uid"],
                             unidade=nome_u[d["uid"]], status="FINALIZADO"))
        if d["pesquisa"] > 2.5:
            grupos.append(dict(id_grupo_pesquisa=str(171_000_000 + i), codigo=f"G{i}",
                               base_pesquisa=f"Grupo {i}", id_coordenador=d["id_servidor"],
                               coordenador=d["nome"], situacao="CONSOLIDADO"))
        if i % 2 == 0:  # metade tem a ponte siape <-> id_servidor
            proj_ens.append(dict(titulo=f"Monitoria {i}", tipo_projeto="MONITORIA",
                                 data_inicio=_dt(date(2020, 1, 1)), data_fim=_dt(date(2020, 12, 31)),
                                 siape=d["siape"], id_coordenador=d["id_servidor"], coordenador=d["nome"]))

    # ------------------------------------------------------------------ extensão
    ext = []

    def acao(coord_nome, uid, ano, tipo="PROJETO", situacao="CONCLUÍDA", disc=None):
        ext.append(dict(id_atividade=str(91_800_000 + len(ext)), tipo_atividade=tipo,
                        titulo=f"Ação {len(ext)}", ano_projeto=ano,
                        data_inicio=_dt(date(ano, 3, 1)), data_fim=_dt(date(ano, 11, 30)),
                        municipio="NATAL", id_unidade=uid, unidade=nome_u[uid], coordenador=coord_nome,
                        area_tematica="EDUCAÇÃO", situacao=situacao, publico_externo=int(rng.integers(0, 300)),
                        quantidade_discentes=disc if disc is not None else int(rng.integers(0, 12))))

    for d in docentes:
        if d["cenario"] in ("substituto",):
            continue
        for _ in range(int(rng.poisson(d["extensao"] * 1.5))):
            acao(d["nome"], d["uid"], int(rng.integers(2023, 2026)),
                 tipo=str(rng.choice(["PROJETO", "PROJETO", "EVENTO", "CURSO", "PROGRAMA"])),
                 situacao=str(rng.choice(["CONCLUÍDA"] * 5 + ["EM EXECUÇÃO", "REMOVIDA"])))
    acao("José  Antônio de Medeiros", 182, 2024, tipo="PROGRAMA", disc=20)     # acento/espaço
    acao(CENARIOS["homonimo_a"], 193, 2024)                                     # resolve pela unidade
    acao(CENARIOS["homonimo_a"], 9, 2024)                                       # ambíguo -> pendência
    acao(CENARIOS["homonimo_tae"], 9, 2025)                                     # TAE x docente -> pendência
    acao("PROFESSOR INEXISTENTE DA SILVA", 182, 2025)                           # sem candidato
    acao("RAIMUNDO NONATO BEZERRA JR", 182, 2025)                               # abreviação -> JUNIOR
    acao("RAIMUNDO NONATO BEZERA JUNIOR", 182, 2025)                            # erro de digitação -> fuzzy
    acao("MARCOS TECNICO ADMINISTRATIVO", 9, 2024)                              # não é docente
    linhas_serv.append(dict(siape="2900003", nome="MARCOS TECNICO ADMINISTRATIVO",
                            categoria="Técnico Administrativo", situacao_servidor="Ativo",
                            id_unidade=9, unidade=nome_u[9]))
    acao(por_cen["sufixo_base"]["nome"], 234, 2022)                             # fora da janela

    # ------------------------------------------------------------------ ausências e funções
    aus = [dict(siape=d["siape"], nome=d["nome"], inicio=_dt(date(2024, 5, 2)), fim=_dt(date(2024, 5, 2)),
                tipo_ausencia="FALTA JUSTIFICADA") for d in docentes[:20]]
    aus += [
        dict(siape=por_cen["afastado"]["siape"], nome="", inicio=_dt(date(2022, 8, 1)), fim="",
             tipo_ausencia="AFASTAMENTO PARA DOUTORADO-NO PAIS"),
        dict(siape=por_cen["gestante"]["siape"], nome="", inicio=_dt(date(2024, 7, 1)),
             fim=_dt(date(2024, 12, 27)), tipo_ausencia="LICENÇA GESTANTE"),
        dict(siape=por_cen["cedido"]["siape"], nome="", inicio=_dt(date(2021, 1, 1)), fim="",
             tipo_ausencia="CESSAO EBSERH"),
        dict(siape=por_cen["sufixo_base"]["siape"], nome="", inicio=_dt(date(2024, 3, 1)),
             fim=_dt(date(2024, 3, 20)), tipo_ausencia="AFAST CONGRESSO,CONFERENCIA E TREINAMENTO NO PAIS"),
    ]
    fun = [
        dict(siape=por_cen["gestao"]["siape"], nome="", sigla="CD-03 ", inicio=_dt(date(2021, 5, 1)),
             fim="", atividade="DIRETOR DE CENTRO"),
        dict(siape=docentes[0]["siape"], nome="", sigla="FSR-01", inicio=_dt(date(2023, 1, 1)),
             fim="", atividade="CHEFE DE DEPARTAMENTO"),  # substituição: não conta
        dict(siape=docentes[1]["siape"], nome="", sigla="FUC-01", inicio=_dt(date(2022, 1, 1)),
             fim="", atividade="COORDENADOR DE CURSO"),   # coordenação: não é direção/chefia
        dict(siape=docentes[2]["siape"], nome="", sigla="FG-01", inicio=_dt(date(2023, 3, 1)),
             fim=_dt(date(2025, 2, 28)), atividade="CHEFE DE DEPARTAMENTO"),  # chefia: conta
    ]

    # ------------------------------------------------------------------ perfis digitais
    perfis = []
    for d in docentes:
        if d["cenario"] == "sem_digital":
            continue
        campos = rng.random(5) < 0.7
        atual = date(2026, 12, 1) - timedelta(days=int(rng.integers(10, 1100)))
        perfis.append(dict(siape=d["siape"], tem_descricao=bool(campos[0]), tem_formacao_texto=bool(campos[1]),
                           tem_areas_interesse=bool(campos[2]), tem_lattes=bool(campos[3]),
                           lattes_url="http://lattes.cnpq.br/0000000000000000" if campos[3] else None,
                           tem_formacao_cadastrada=bool(campos[4]),
                           lattes_atualizacao=atual.isoformat() if campos[3] else None,
                           canais="https://github.com/exemplo" if rng.random() < 0.15 else "",
                           pagina_valida=True, dt_coleta="2026-12-01"))

    # ------------------------------------------------------------------ escrita
    ins = Insumos(fonte="simulada")
    ins.arquivos = {
        "docentes": [_escrever(raiz, "docentes", "docentes.csv", H["docentes"], linhas_doc)],
        "pessoas": [_escrever(raiz, "pessoas", "servidores.csv", H["servidores"], linhas_serv)],
        "unidades": [_escrever(raiz, "unidades", "unidades.csv", H["unidades"], linhas_un)],
        "unidades_academicas": [_escrever(raiz, "unidades-academicas", "unidadesacademica.csv",
                                          H["unidades_academicas"], linhas_ac)],
        "avaliacoes": [_escrever(raiz, "avaliacoes-de-docencia", "avaliacoes.csv", H["avaliacoes"], avaliacoes)],
        "pesquisadores": [_escrever(raiz, "pesquisadores", "pesquisadores.csv", H["pesquisadores"], pesq)],
        "bolsistas": [_escrever(raiz, "bolsistas", "bolsistas.csv", H["bolsistas"], bols)],
        "grupos": [_escrever(raiz, "grupos-de-pesquisa", "grupos.csv", H["grupos"], grupos)],
        "projetos_ensino": [_escrever(raiz, "projetos-de-ensino", "projetos.csv", H["projetos_ensino"], proj_ens)],
        "extensao": [_escrever(raiz, "atividades-de-extensao", "extensao.csv", H["extensao"], ext)],
        "ausencias": [_escrever(raiz, "ausencias", "ausencias.csv", H["ausencias"], aus)],
        "funcoes": [_escrever(raiz, "funcoes", "funcoes.csv", H["funcoes"], fun)],
    }
    for p in PERIODOS:
        rot = f"{p // 10}-{p % 10}"
        ins.turmas[p] = _escrever(raiz, "turmas", f"turmas-{rot}.csv", H["turmas"], turmas[p])
        ins.matriculas[p] = _escrever(raiz, "matriculas", f"matriculas-{rot}.csv", H["matriculas"], matriculas[p])
    todos = [c for v in ins.arquivos.values() for c in v] + list(ins.turmas.values()) + list(ins.matriculas.values())
    ins.manifesto = {str(c.relative_to(raiz)).replace("\\", "/"): sha256(c) for c in todos}
    return ins, PERIODOS, pd.DataFrame(perfis)
