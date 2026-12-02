import uuid

import pytest
from fastapi.testclient import TestClient

from app import relatos as mod
from app.main import app


@pytest.fixture(scope="module")
def c():
    with TestClient(app) as cliente:
        yield cliente


def _docente_com_disciplinas(c):
    b = c.app.state.base
    siape = next(s for s, lista in b.disciplinas.items() if len(lista) >= 2 and s in b.por_siape)
    return siape, [d["id"] for d in b.disciplinas[siape]]


def _disp():
    return {"X-Dispositivo": str(uuid.uuid4())}


def test_lista_disciplinas_sem_relatos(c):
    siape, ids = _docente_com_disciplinas(c)
    r = c.get(f"/docentes/{siape}/disciplinas").json()
    assert r["relatos_disponiveis"] and [d["id"] for d in r["disciplinas"]] == ids
    assert all(d["relatos"]["total"] == 0 and d["meu_relato"] is None for d in r["disciplinas"])


def test_enviar_trocar_e_apagar(c):
    siape, ids = _docente_com_disciplinas(c)
    eu, outro = _disp(), _disp()
    url = f"/docentes/{siape}/disciplinas/{ids[0]}/relato"
    assert c.put(url, json={"resultado": "APROVADO"}, headers=eu).status_code == 200
    r = c.put(url, json={"resultado": "REPROVADO"}, headers=outro).json()
    d0 = r["disciplinas"][0]
    assert d0["relatos"] == {"aprovados": 1, "reprovados": 1, "total": 2, "taxa_aprovacao": 50.0}
    assert d0["meu_relato"] == "REPROVADO"
    # o mesmo dispositivo troca o relato, não soma outro
    r = c.put(url, json={"resultado": "APROVADO"}, headers=outro).json()
    assert r["geral"] == {"aprovados": 2, "reprovados": 0, "total": 2, "taxa_aprovacao": 100.0}
    # aparece no resumo, no detalhe e na lista
    assert c.get("/relatos/resumo").json()["por_docente"][siape]["total"] == 2
    assert c.get(f"/docentes/{siape}").json()["relatos"]["total"] == 2
    assert c.delete(url, headers=outro).json()["geral"]["total"] == 1
    assert c.delete(url, headers=outro).status_code == 404


def test_validacoes(c):
    siape, ids = _docente_com_disciplinas(c)
    url = f"/docentes/{siape}/disciplinas/{ids[0]}/relato"
    assert c.put(url, json={"resultado": "APROVADO"}).status_code == 400  # sem dispositivo
    assert c.put(url, json={"resultado": "APROVADO"}, headers={"X-Dispositivo": "abc"}).status_code == 400
    assert c.put(url, json={"resultado": "TALVEZ"}, headers=_disp()).status_code == 422
    assert c.put(f"/docentes/{siape}/disciplinas/nao-existe/relato", json={"resultado": "APROVADO"},
                 headers=_disp()).status_code == 404
    assert c.put(f"/docentes/0/disciplinas/{ids[0]}/relato", json={"resultado": "APROVADO"},
                 headers=_disp()).status_code == 404


def test_limite_por_dispositivo(c, monkeypatch):
    monkeypatch.setattr(mod, "LIMITE_POR_HORA_DISPOSITIVO", 2)
    b = c.app.state.base
    eu = _disp()
    pares = [(s, d["id"]) for s, lista in b.disciplinas.items() if s in b.por_siape for d in lista][:3]
    codigos = [c.put(f"/docentes/{s}/disciplinas/{i}/relato", json={"resultado": "APROVADO"}, headers=eu).status_code
               for s, i in pares]
    assert codigos == [200, 200, 429]


def test_filtros_por_relatos_e_disciplina(c):
    siape, ids = _docente_com_disciplinas(c)
    url = f"/docentes/{siape}/disciplinas/{ids[1]}/relato"
    for res in ["APROVADO", "APROVADO", "APROVADO", "REPROVADO"]:
        c.put(url, json={"resultado": res}, headers=_disp())
    taxa = c.get("/relatos/resumo").json()["por_docente"][siape]["taxa_aprovacao"]
    r = c.get("/docentes", params={"aprovacao_min": taxa, "limit": 500}).json()
    assert siape in {d["siape"] for d in r["itens"]}
    assert all(d["relatos"]["taxa_aprovacao"] >= taxa for d in r["itens"])
    assert siape not in {d["siape"] for d in c.get("/docentes", params={"aprovacao_max": taxa - 1, "limit": 500}).json()["itens"]}
    assert c.get("/docentes", params={"ordem": "aprovacao", "limit": 1}).json()["itens"][0]["relatos"]["total"] > 0
    # disciplina: só quem lecionou
    disc = c.get(f"/disciplinas/{ids[1]}").json()
    lista = c.get("/docentes", params={"disciplina": ids[1], "limit": 500}).json()
    assert {d["siape"] for d in lista["itens"]} == set(disc["siapes"])
    busca = c.get("/disciplinas", params={"q": disc["nome"][:6]}).json()
    assert any(x["id"] == ids[1] for x in busca) or len(busca) == 20
    assert c.get("/docentes", params={"disciplina": "nao-existe"}).status_code == 404
    est = c.get("/docentes/estatisticas", params={"relatos_min": 1}).json()
    assert est["relatos"]["total"] >= 4 and est["relatos"]["docentes_com_relatos"] == est["total"]
