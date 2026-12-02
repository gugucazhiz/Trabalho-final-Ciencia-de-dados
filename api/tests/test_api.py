import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as cliente:
        yield cliente


def test_health(c):
    r = c.get("/health").json()
    assert r["status"] == "ok" and r["docentes"] > 0


def test_lista_paginada_e_ordenada(c):
    r = c.get("/docentes", params={"limit": 20}).json()
    assert r["total"] >= len(r["itens"]) == 20
    scores = [d["score"] for d in r["itens"]]
    assert scores == sorted(scores, reverse=True)
    assert "componentes" not in r["itens"][0]


def test_filtros(c):
    r = c.get("/docentes", params=[("estrelas", 5), ("estrelas", 4), ("limit", 500)]).json()
    assert r["itens"] and all(d["estrelas"] in (4, 5) for d in r["itens"])
    ced = c.get("/docentes", params={"situacao": "flag_cedido"}).json()
    assert all(not d["elegivel"] for d in ced["itens"])
    assert c.get("/docentes", params={"estrelas": 7}).status_code == 422


def test_busca_sem_acento(c):
    primeiro = c.get("/docentes", params={"limit": 1}).json()["itens"][0]
    termo = primeiro["nome"].split()[0].upper()
    r = c.get("/docentes", params={"q": termo}).json()
    assert any(d["siape"] == primeiro["siape"] for d in r["itens"])


def test_ordem_por_dimensao_null_no_fim(c):
    itens = c.get("/docentes", params={"ordem": "ensino", "limit": 500, "elegivel": True}).json()["itens"]
    vals = [d["notas"]["ensino"] for d in itens]
    nao_nulos = [v for v in vals if v is not None]
    assert nao_nulos == sorted(nao_nulos, reverse=True)


def test_detalhe(c):
    siape = c.get("/docentes", params={"limit": 1}).json()["itens"][0]["siape"]
    d = c.get(f"/docentes/{siape}").json()
    assert d["siape"] == siape and d["componentes"]
    assert c.get("/docentes/0").status_code == 404


def test_unidades_e_centros(c):
    centros = c.get("/centros").json()
    assert centros and "estatisticas" in centros[0]
    cid = centros[0]["id"]
    det = c.get(f"/centros/{cid}").json()
    assert det["unidades"]
    uid = det["unidades"][0]["id"]
    u = c.get(f"/unidades/{uid}").json()
    assert u["docentes"] and all(d["unidade"]["id"] == uid for d in u["docentes"])
    assert c.get("/centros/-1").status_code == 404


def test_metadados(c):
    assert c.get("/metodologia").json()["indicadores"]
    assert "universo" in c.get("/qualidade").json()
    est = c.get("/docentes/estatisticas").json()
    assert sum(est["distribuicao_estrelas"].values()) == est["elegiveis"]
