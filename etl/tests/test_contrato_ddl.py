"""Contrato: cada CSV da base curada tem exatamente as colunas (e a ordem) do DDL."""
from pathlib import Path

import pandas as pd
import pytest

from ranking_etl.saida import colunas_ddl

DDL = Path(__file__).resolve().parents[2] / "sql" / "001_schema_dw.sql"


def test_todas_as_tabelas_do_ddl_sao_geradas(sim):
    ddl = colunas_ddl(DDL.read_text(encoding="utf-8"))
    geradas = {k.split(".", 1)[1] for k in sim["tabelas"]}
    assert set(ddl) == geradas


@pytest.mark.parametrize("tabela", sorted(colunas_ddl(DDL.read_text(encoding="utf-8"))))
def test_colunas_batem_com_o_ddl(sim, tabela):
    ddl = colunas_ddl(DDL.read_text(encoding="utf-8"))[tabela]
    nome = next(k for k in sim["tabelas"] if k.endswith("." + tabela))
    csv = pd.read_csv(sim["raiz"] / "curated" / "tabelas" / f"{nome}.csv", nrows=0).columns.tolist()
    assert csv == ddl


def test_chaves_primarias_do_fato_central_sao_unicas(sim):
    f = sim["tabelas"]["dw.fato_ranking_docente"]
    assert not f.duplicated(["sk_ciclo", "sk_docente"]).any()
    assert f["sk_docente"].notna().all() and f["sk_unidade"].notna().all()


def test_integridade_referencial_dos_fatos(sim):
    t = sim["tabelas"]
    docs = set(t["dw.dim_docente"]["sk_docente"])
    for nome in ["dw.fato_ranking_docente", "dw.fato_avaliacao_turma", "dw.fato_score_componente",
                 "dw.fato_participacao_extensao", "dw.fato_orientacao_ic", "dw.bridge_ranking_selo"]:
        assert set(t[nome]["sk_docente"]) <= docs, nome
    unid = set(t["dw.dim_unidade"]["sk_unidade"])
    assert set(t["dw.dim_docente"]["sk_unidade_lotacao"]) <= unid
