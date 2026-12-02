"""Cenários plantados no simulador: cada regra de negócio documentada tem um teste."""
import json

import numpy as np
import pandas as pd
import pytest


def _pend(sim):
    return sim["tabelas"]["core.vinculo_pendente"]


# ---------------------------------------------------------------- universo
def test_substituto_fica_fora_do_universo(sim):
    siape = sim["siape_de"]["substituto"][0]
    assert siape not in set(sim["ranking"]["siape"])


def test_cedido_entra_inelegivel_sem_posicao_nem_estrela(linha):
    r = linha("cedido")
    assert r["flag_cedido"] and not r["flag_elegivel_ranking"]
    assert pd.isna(r["posicao_geral"]) and pd.isna(r["estrelas"])


# ---------------------------------------------------------------- exceções
def test_afastado_toda_janela_tem_ensino_nulo_e_peso_redistribuido(linha):
    r = linha("afastado")
    assert r["flag_afastado_capacitacao"] and r["semestres_disponiveis"] == 0
    assert np.isnan(r["n_ensino"]) and r["peso_ef_ensino"] == 0
    assert r["score_final"] == r["score_final"]  # tem nota
    soma = r["peso_ef_pesquisa"] + r["peso_ef_extensao"] + r["peso_ef_digital"]
    assert soma == pytest.approx(1.0, abs=0.002)


def test_gestao_sem_turma_nao_e_penalizado(linha):
    r = linha("gestao")
    assert r["flag_cargo_gestao"] and np.isnan(r["n_ensino"])


def test_funcao_de_substituicao_fsr_nao_conta_como_gestao(sim):
    fun = pd.read_csv(sim["ins"].um("funcoes"), sep=";", dtype=str)
    siape_fsr = fun.loc[fun["sigla"].str.startswith("FSR"), "siape"].iloc[0]
    r = sim["ranking"].set_index("siape").loc[siape_fsr]
    assert not r["flag_cargo_gestao"]


def test_licenca_gestante_desconta_semestre(linha):
    r = linha("gestante")
    assert r["flag_licenca_prolongada"] and r["semestres_disponiveis"] == 5
    assert r["flag_ingresso_recente"]


def test_departamento_pequeno_normaliza_pelo_centro(sim):
    u = sim["ranking"]
    hist = u[u["id_unidade_lotacao"] == 5486]
    assert len(hist) == 3 and (hist["grupo_nivel"] == "CENTRO").all() and (hist["grupo_id"] == 1482).all()


# ---------------------------------------------------------------- ensino
def test_amortecimento_bayesiano_puxa_turma_pequena_para_o_prior(sim):
    f = sim["tabelas"]["dw.fato_avaliacao_turma"]
    t = f[(f["qtd_discentes_turma"] == 2) & (f["nota_bruta"] >= 9.9)].iloc[0]
    k = 10
    assert pd.isna(t["taxa_resposta"]), "portal não publica respondentes: taxa fica nula"
    n_ef = 2
    esperado = (n_ef * t["nota_bruta"] + k * t["prior_departamento"]) / (n_ef + k)
    assert t["nota_amortecida"] == pytest.approx(esperado)
    assert t["nota_amortecida"] - t["prior_departamento"] < 0.2 * (t["nota_bruta"] - t["prior_departamento"])


def test_turma_compartilhada_gera_uma_linha_por_docente(sim):
    f = sim["tabelas"]["dw.fato_avaliacao_turma"]
    assert (f.groupby("id_turma")["sk_docente"].nunique() == 2).any()


def test_avaliacao_com_nome_antigo_vincula_pela_turma(sim):
    x = sim["tabelas"]["core.xref_identificador"]
    mestre = sim["tabelas"]["core.docente_mestre"]
    id_m = mestre.loc[mestre["siape"] == sim["siape_de"]["nome_mudou"][0], "id_docente_mestre"].iloc[0]
    v = x[(x["id_docente_mestre"] == id_m) & (x["tipo_identificador"] == "ID_DOCENTE_SIGAA")]
    assert len(v) == 1 and v["confianca"].iloc[0] == 0.90


def test_aposentado_fica_fora_do_universo_e_registrado(sim):
    p = _pend(sim)
    assert ((p["dataset_origem"] == "avaliacoes-de-docencia") & (p["motivo"] == "FORA_DO_UNIVERSO")).sum() == 1


# ---------------------------------------------------------------- extensão / identidade
def test_homonimo_resolvido_pela_unidade_e_ambiguo_vai_para_quarentena(sim):
    f = sim["tabelas"]["dw.fato_participacao_extensao"]
    p = _pend(sim)
    homo = p[(p["motivo"] == "HOMONIMO") & (p["nome_informado"] == "JOSE CARLOS DA SILVA")]
    assert len(homo) == 1 and len(json.loads(homo["candidatos"].iloc[0])) == 2
    assert (f["metodo_vinculo"] == "NOME_UNIDADE").any()


def test_homonimo_com_servidor_tecnico_nao_e_atribuido(sim):
    p = _pend(sim)
    assert ((p["motivo"] == "HOMONIMO") & (p["nome_informado"] == "MARIA DAS GRACAS SOUZA")).sum() == 1


def test_erro_de_digitacao_gera_pendencia_fuzzy_e_nao_pontua(sim):
    p = _pend(sim)
    fz = p[p["motivo"] == "FUZZY_BAIXA_CONFIANCA"]
    assert len(fz) == 1 and "BEZERRA JUNIOR" in fz["candidatos"].iloc[0]


def test_acento_e_espaco_duplo_casam(sim, linha):
    assert linha("acento")["qtd_acoes_extensao"] >= 1


def test_tecnico_coordenando_nao_vira_pendencia(sim):
    assert "MARCOS TECNICO ADMINISTRATIVO" not in set(_pend(sim)["nome_informado"].dropna())


# ---------------------------------------------------------------- pesquisa / digital / score
def test_outlier_de_ic_e_winsorizado(sim, linha):
    est = sim["tabelas"]["dw.fato_estatistica_grupo"]
    e = est[(est["sk_indicador"] == 4) & (est["id_grupo_normalizacao"] == 182)].iloc[0]
    assert e["p95"] < e["maximo"], "o teto da normalização deve ser o p95, não o outlier"
    out = linha("outlier_ic")
    bo = pd.read_csv(sim["ins"].um("bolsistas"), sep=";", dtype=str)
    bo = bo[bo["orientador"] == "OUTLIER ORIENTADOR SIMULADO"]
    na_janela = bo["inicio"].str[:4].astype(int).between(2023, 2025).sum()
    assert len(bo) == 40 and out["qtd_orientacoes_ic"] == na_janela  # só conta o que começou na janela
    c = sim["componentes"]
    ic = c[(c["codigo"] == "PESQ_IC") & c["siape"].isin(sim["ranking"].query("id_unidade_lotacao == 182")["siape"])]
    assert ic["valor_normalizado"].max() == 100
    # com winsorização o teto é o p95; sem ela seria o máximo (o outlier) e comprimiria todos
    quatro = ic[ic["valor_bruto"] == 4]
    assert len(quatro) > 0
    com_winsor = 100 * (np.log1p(4) - e["p05"]) / (e["p95"] - e["p05"])
    sem_winsor = 100 * (np.log1p(4) - e["minimo"]) / (e["maximo"] - e["minimo"])
    assert quatro["valor_normalizado"].iloc[0] == pytest.approx(com_winsor, abs=0.01)
    assert com_winsor > sem_winsor + 10


def test_sem_perfil_digital_redistribui_peso(linha):
    r = linha("sem_digital")
    assert np.isnan(r["n_digital"]) and r["peso_ef_digital"] == 0
    assert r["peso_ef_ensino"] == pytest.approx(0.35 / 0.85, abs=0.001)


def test_contribuicoes_somam_o_score(sim):
    """Indicadores somam o score_base; o bônus de direção/chefia fica à parte."""
    c = sim["componentes"].groupby("siape")["contribuicao_pontos"].sum()
    s = sim["ranking"].set_index("siape")["score_base"]
    dif = (c - s.reindex(c.index)).abs().dropna()
    assert dif.max() < 0.05


def test_score_dentro_de_0_100_e_estrelas_coerentes(sim):
    r = sim["ranking"]
    ok = r["score_final"].dropna()
    assert ok.between(0, 100).all()
    e = r[r["flag_elegivel_ranking"]]
    assert (e.loc[e["score_final"] >= 85, "estrelas"] == 5).all()
    assert (e.loc[e["score_final"] < 30, "estrelas"] == 1).all()


def test_posicoes_sao_densas_em_empates(sim):
    r = sim["ranking"].dropna(subset=["posicao_geral"]).sort_values("posicao_geral")
    assert r["posicao_geral"].iloc[0] == 1
    assert (r.groupby("score_final")["posicao_geral"].nunique() == 1).all()


def test_json_publico_tem_decomposicao(sim):
    doc = json.loads((sim["raiz"] / "curated" / "ranking_publico.json").read_text(encoding="utf-8"))
    d = doc["docentes"][0]
    assert d["posicao_geral"] == 1 and d["componentes"]
    assert sum(c["pontos"] or 0 for c in d["componentes"]) == pytest.approx(d["score_base"], abs=0.05)
    assert d["score"] == pytest.approx(d["score_base"] + d["bonus_gestao"], abs=0.011)
    assert doc["metadados"]["metodologia"]["pesos"]["ENSINO"] == 0.35


def test_matriculados_conta_alunos_distintos_e_nao_linhas(sim):
    """O CSV real tem uma linha por unidade avaliativa; a turma não pode inflar 3x."""
    m = pd.concat(pd.read_csv(c, sep=";", dtype=str) for c in sim["ins"].matriculas.values())
    aptos = m[~m["descricao"].isin(["CANCELADO", "TRANCADO"])]
    esperado = aptos.groupby("id_turma")["discente"].nunique()
    f = sim["tabelas"]["dw.fato_avaliacao_turma"]
    obs = f.drop_duplicates("id_turma").set_index(f.drop_duplicates("id_turma")["id_turma"].astype(str))["qtd_matriculados"]
    assert (obs == esperado.reindex(obs.index)).all()


# ---------------------------------------------------------------- direção/chefia (v1.1.0)
def _por_funcao(sim, sigla):
    fun = pd.read_csv(sim["ins"].um("funcoes"), sep=";", dtype=str)
    siape = fun.loc[fun["sigla"].str.strip().str.startswith(sigla), "siape"].iloc[0]
    return sim["ranking"].set_index("siape").loc[siape]


def test_coordenacao_de_curso_nao_e_direcao_nem_chefia(sim):
    r = _por_funcao(sim, "FUC")
    assert not r["flag_cargo_gestao"] and r["bonus_gestao"] == 0


def test_chefia_de_departamento_recebe_flag_e_bonus_de_5_pontos(sim):
    r = _por_funcao(sim, "FG")
    assert r["flag_cargo_gestao"]
    assert r["score_final"] == pytest.approx(min(100, r["score_base"] + 5), abs=0.011)
    assert r["bonus_gestao"] == pytest.approx(r["score_final"] - r["score_base"], abs=0.011)


def test_bonus_so_para_quem_tem_a_flag_e_respeita_teto(sim):
    r = sim["ranking"].dropna(subset=["score_base"])
    sem = r[~r["flag_cargo_gestao"].astype(bool)]
    assert (sem["bonus_gestao"] == 0).all() and (sem["score_final"] == sem["score_base"]).all()
    assert (r["score_final"] <= 100).all()


def test_estrelas_e_posicao_usam_o_score_com_bonus(sim, linha):
    r = linha("gestao")
    assert r["bonus_gestao"] > 0
    from ranking_etl.score import estrelas
    assert r["estrelas"] == estrelas(pd.Series([r["score_final"]])).iloc[0]
