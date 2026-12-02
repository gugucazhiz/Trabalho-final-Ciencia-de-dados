import pandas as pd

from ranking_etl.disciplinas import disciplinas_por_docente


def _turmas():
    return pd.DataFrame([
        # siape, id_turma, componente, período, nível
        ("1", "t1", "10", 20231, "GRADUAÇÃO"),
        ("1", "t2", "10", 20252, "GRADUAÇÃO"),
        ("1", "t2", "10", 20252, "GRADUAÇÃO"),  # turma repetida não conta duas vezes
        ("1", "t3", "20", 20241, "GRADUAÇÃO"),
        ("2", "t4", "99", 20251, "TÉCNICO"),  # componente fora do catálogo
        ("3", "t5", "10", 20251, "GRADUAÇÃO"),  # fora do universo
    ], columns=["siape", "id_turma", "id_componente_curricular", "sk_periodo", "nivel_ensino"])


def test_agrupa_por_docente_e_componente():
    comp = pd.DataFrame({"id_componente": ["10", "20"], "codigo": ["DCA0101", "DCA0202"], "nome": ["CÁLCULO I", "FÍSICA"]})
    d = disciplinas_por_docente(_turmas(), comp, {"1", "2"})
    assert set(d) == {"1", "2"}
    calc, fis = d["1"]  # mais recente primeiro
    assert calc == {"id": "10", "codigo": "DCA0101", "nome": "CÁLCULO I", "nivel": "GRADUAÇÃO",
                    "periodos": ["2025.2", "2023.1"], "turmas": 2}
    assert fis["codigo"] == "DCA0202"


def test_componente_sem_catalogo_recebe_nome_generico():
    vazio = pd.DataFrame(columns=["id_componente", "codigo", "nome"])
    d = disciplinas_por_docente(_turmas(), vazio, {"2"})
    assert d["2"][0]["nome"] == "Componente 99" and d["2"][0]["codigo"] is None
