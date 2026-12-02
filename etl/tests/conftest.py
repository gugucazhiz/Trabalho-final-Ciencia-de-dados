import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ranking_etl.pipeline import executar  # noqa: E402
from ranking_etl.simulador import CENARIOS, gerar  # noqa: E402


@pytest.fixture(scope="session")
def sim(tmp_path_factory):
    """Roda o pipeline inteiro uma vez sobre o dataset simulado."""
    raiz = tmp_path_factory.mktemp("sim")
    ins, periodos, perfis = gerar(raiz / "raw")
    res = executar(ins, periodos, raiz / "curated", perfis, data_ref=date(2026, 12, 1))
    res["raiz"] = raiz
    res["ins"] = ins
    docentes = pd.read_csv(ins.um("docentes"), sep=";", dtype=str)
    res["siape_de"] = {cen: docentes.loc[docentes["nome"] == nome, "siape"].tolist()
                       for cen, nome in CENARIOS.items()}
    return res


@pytest.fixture
def linha(sim):
    r = sim["ranking"].set_index("siape")

    def _linha(cenario: str, i: int = 0):
        return r.loc[sim["siape_de"][cenario][i]]
    return _linha
