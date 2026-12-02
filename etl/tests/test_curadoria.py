"""Ciclo completo da curadoria: planilha gerada -> decisões -> importação -> nova execução."""
from datetime import date

import pandas as pd
from openpyxl import load_workbook

from ranking_etl.curadoria import DECISOES, _decidir, importar
from ranking_etl.pipeline import executar


def _linha_por_nome(ws, nome):
    for r in ws.iter_rows(min_row=2):
        if r[5].value == nome:
            return r
    raise AssertionError(f"{nome} não está na planilha")


def test_planilha_tem_abas_formulas_e_validacao(sim):
    wb = load_workbook(sim["raiz"] / "curated" / "revisao_pendencias.xlsx")
    assert wb.sheetnames == ["Leia-me", "Revisao", "Resumo", "Docentes"]
    ws = wb["Revisao"]
    assert ws["O2"].value.startswith("=IF(K2=") and ws["Q2"].value.startswith("=IF(OR(K2=")
    assert any("Candidato 1" in dv.formula1 for dv in ws.data_validations.dataValidation)
    nomes = {r[5].value for r in ws.iter_rows(min_row=2)}
    assert {"JOSE CARLOS DA SILVA", "MARIA DAS GRACAS SOUZA", "RAIMUNDO NONATO BEZERA JUNIOR",
            "PROFESSOR INEXISTENTE DA SILVA"} <= nomes
    # o caso de erro de digitação traz o docente certo como 1º candidato
    r = _linha_por_nome(ws, "RAIMUNDO NONATO BEZERA JUNIOR")
    assert r[19].value == sim["siape_de"]["sufixo_junior"][0]


def test_decidir_espelha_as_formulas():
    assert _decidir(None, None, "1", "2", "3") == ("Pendente", None)
    assert _decidir("Não sei", None, "1", "2", "3") == ("Pendente", None)
    assert _decidir("Candidato 2", None, "1", "2", "3") == ("Vincular", "2")
    assert _decidir("Candidato 3", None, "1", "2", "") == ("Falta SIAPE", None)
    assert _decidir("Outro SIAPE", 1234567, None, None, None) == ("Vincular", "1234567")
    assert _decidir("Outro SIAPE", 1234567.0, None, None, None) == ("Vincular", "1234567")
    assert _decidir("Não é docente do quadro", None, "1", "", "") == ("Descartar", None)
    assert set(DECISOES) >= {"Candidato 1", "Outro SIAPE", "Não sei"}


def test_ciclo_completo_importa_e_reprocessa(sim, tmp_path):
    xlsx = sim["raiz"] / "curated" / "revisao_pendencias.xlsx"
    wb = load_workbook(xlsx)
    ws = wb["Revisao"]
    _linha_por_nome(ws, "RAIMUNDO NONATO BEZERA JUNIOR")[10].value = "Candidato 1"
    _linha_por_nome(ws, "PROFESSOR INEXISTENTE DA SILVA")[10].value = "Não é docente do quadro"
    _linha_por_nome(ws, "JOSE CARLOS DA SILVA")[10].value = "Não sei"
    maria = _linha_por_nome(ws, "MARIA DAS GRACAS SOUZA")
    maria[10].value, maria[11].value = "Outro SIAPE", "9999999"  # não existe no quadro
    preenchida = tmp_path / "revisada.xlsx"
    wb.save(preenchida)

    cur = tmp_path / "curadoria"
    r = importar(preenchida, cur, log=lambda *_: None)
    assert r["vinculos"] == 1 and r["descartes"] == 1
    assert len(r["problemas"]) == 1 and "9999999" in r["problemas"][0]

    res = executar(sim["ins"], [20231, 20232, 20241, 20242, 20251, 20252], tmp_path / "out",
                   None, manuais=cur / "vinculos_manuais.csv", descartes=cur / "descartes.csv",
                   data_ref=date(2026, 12, 1))
    ext = res["tabelas"]["dw.fato_participacao_extensao"]
    assert (ext["metodo_vinculo"] == "MANUAL").sum() == 1
    pend = res["tabelas"]["core.vinculo_pendente"]
    assert (pend.loc[pend["nome_informado"] == "PROFESSOR INEXISTENTE DA SILVA", "status_revisao"] == "DESCARTADO").all()
    assert "RAIMUNDO NONATO BEZERA JUNIOR" not in set(pend["nome_informado"].dropna())
    nova = load_workbook(tmp_path / "out" / "revisao_pendencias.xlsx")["Revisao"]
    restantes = {row[5].value for row in nova.iter_rows(min_row=2)}
    assert restantes == {"JOSE CARLOS DA SILVA", "MARIA DAS GRACAS SOUZA"}


def test_nova_decisao_substitui_a_anterior(tmp_path):
    cur = tmp_path / "c"
    cur.mkdir()
    pd.DataFrame([dict(tipo_identificador="ACAO_EXTENSAO", valor="1", siape="111", justificativa="",
                       revisado_por="", data="")]).to_csv(cur / "vinculos_manuais.csv", sep=";", index=False)
    from openpyxl import Workbook
    wb = Workbook()
    d = wb.active
    d.title = "Docentes"
    d.append(["SIAPE"]); d.append(["111"])
    ws = wb.create_sheet("Revisao")
    ws.append(["h"] * 23)
    ws.append([1] + [None] * 9 + ["Não é docente do quadro", None, "erro anterior", "Ana", None, None, None,
                                  "ACAO_EXTENSAO", "1", "111", None, None, None])
    wb.save(tmp_path / "p.xlsx")
    importar(tmp_path / "p.xlsx", cur, log=lambda *_: None)
    assert pd.read_csv(cur / "vinculos_manuais.csv", sep=";", dtype=str).empty
    assert pd.read_csv(cur / "descartes.csv", sep=";", dtype=str)["valor"].tolist() == ["1"]
