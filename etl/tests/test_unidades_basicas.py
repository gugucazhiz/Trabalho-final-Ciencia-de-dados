"""Testes de unidade: limpeza, normalização, faixas e composição do score."""
import numpy as np
import pandas as pd
import pytest

from ranking_etl.config import METODOLOGIA
from ranking_etl.limpeza import normalizar_nome, para_data, para_numero
from ranking_etl.saida import aplicar_scd2, nome_exibicao
from ranking_etl.score import compor_score, estrelas, normalizar_minmax


@pytest.mark.parametrize("entrada,esperado", [
    ("José  Antônio de Medeiros", "JOSE ANTONIO DE MEDEIROS"),
    ("RAIMUNDO NONATO BEZERRA JR", "RAIMUNDO NONATO BEZERRA JUNIOR"),
    ("Raimundo Nonato Bezerra Jr.", "RAIMUNDO NONATO BEZERRA JUNIOR"),
    ("MARIA D'ÁVILA", "MARIA DAVILA"),
    ("  ana   maria  ", "ANA MARIA"),
])
def test_normalizar_nome(entrada, esperado):
    assert normalizar_nome(entrada) == esperado


def test_sufixo_nao_e_removido():
    assert normalizar_nome("RAIMUNDO SILVA") != normalizar_nome("RAIMUNDO SILVA JUNIOR")


def test_para_data_formatos_do_portal():
    s = pd.Series(["2025/08/25 00:00:00.000", "2006/07/24 00:00:00.000000000", "01/05/1993",
                   "2107/06/02 00:00:00.000", None])
    d = para_data(s)
    assert d[0] == pd.Timestamp("2025-08-25")
    assert d[1] == pd.Timestamp("2006-07-24")
    assert d[2] == pd.Timestamp("1993-05-01")
    assert pd.isna(d[3]), "data absurda (2107) deve virar NaT"
    assert pd.isna(d[4])


def test_para_numero_virgula_decimal():
    assert para_numero(pd.Series(["1308,79", "21.0", ""])).tolist()[:2] == [1308.79, 21.0]


@pytest.mark.parametrize("v,lo,hi,esperado", [
    (5, 0, 10, 50.0), (12, 0, 10, 100.0), (-1, 0, 10, 0.0),   # winsorização embutida
    (0, 0, 0, 0.0), (3, 0, 0, 100.0),                           # grupo degenerado em zero
    (2, 2, 2, 50.0),                                            # todos empatados em valor positivo
])
def test_normalizar_minmax(v, lo, hi, esperado):
    assert normalizar_minmax(v, lo, hi) == esperado


@pytest.mark.parametrize("score,n", [(100, 5), (85, 5), (84.99, 4), (70, 4), (69.99, 3), (50, 3),
                                     (49.99, 2), (30, 2), (29.99, 1), (0, 1)])
def test_faixas_de_estrelas(score, n):
    assert estrelas(pd.Series([score])).iloc[0] == n


def test_redistribuicao_de_peso_quando_dimensao_e_nula():
    comp = pd.DataFrame([
        dict(siape="1", codigo="ENS_AVAL", dimensao="ENSINO", peso_na_dimensao=1.0, valor_normalizado=np.nan),
        dict(siape="1", codigo="PESQ_IC", dimensao="PESQUISA", peso_na_dimensao=1.0, valor_normalizado=80.0),
        dict(siape="1", codigo="EXT_ACOES", dimensao="EXTENSAO", peso_na_dimensao=1.0, valor_normalizado=40.0),
        dict(siape="1", codigo="DIG_PERFIL", dimensao="DIGITAL", peso_na_dimensao=1.0, valor_normalizado=100.0),
    ])
    notas, c = compor_score(comp, METODOLOGIA)
    r = notas.loc["1"]
    assert np.isnan(r["n_ensino"]) and r["peso_ef_ensino"] == 0
    # 0.30/0.65, 0.20/0.65, 0.15/0.65
    esperado = (0.30 * 80 + 0.20 * 40 + 0.15 * 100) / 0.65
    assert r["score_final"] == pytest.approx(esperado, abs=0.01)
    assert c["contribuicao_pontos"].sum() == pytest.approx(r["score_final"], abs=0.02)


def test_nome_exibicao():
    assert nome_exibicao("ADA CRISTINA DOS SANTOS") == "Ada Cristina dos Santos"


def test_scd2_fecha_versao_quando_lotacao_muda():
    base = dict(siape="1", nome="A", formacao="DOUTORADO", categoria="X", classe_funcional="C",
                vinculo="Ativo", regime_trabalho="DE", sk_unidade_lotacao=10)
    v1 = aplicar_scd2(None, pd.DataFrame([base]), pd.Timestamp("2025-01-01").date())
    v1["valido_de"] = v1["valido_de"].astype(str)
    mudou = dict(base, sk_unidade_lotacao=20)
    v2 = aplicar_scd2(v1.astype(str).assign(sk_docente=v1["sk_docente"]), pd.DataFrame([mudou]),
                      pd.Timestamp("2026-01-01").date())
    assert len(v2) == 2
    assert v2["registro_atual"].astype(str).str.lower().tolist() == ["false", "true"]
    assert v2["sk_docente"].astype(int).tolist() == [1, 2]


def test_indicador_nao_observado_no_grupo_vira_nulo_e_nao_zero():
    from ranking_etl.score import normalizar_indicadores
    u = pd.DataFrame({"siape": list("abcdef"), "id_unidade_lotacao": [1, 1, 1, 2, 2, 2],
                      "id_centro": 9, "grupo_nivel": "UNIDADE", "grupo_id": [1, 1, 1, 2, 2, 2],
                      "flag_elegivel_ranking": True})
    brutos = pd.DataFrame({"ENS_CARGA": [0, 0, 0, 0, 30, 60]}, index=list("abcdef"))
    comp, _ = normalizar_indicadores(brutos, u, METODOLOGIA)
    norm = comp.set_index("siape")["valor_normalizado"]
    assert norm[["a", "b", "c"]].isna().all(), "ninguém na unidade 1 tem o dado: não observado"
    assert norm["d"] == 0 and norm["f"] == 100
