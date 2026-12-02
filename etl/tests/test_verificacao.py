"""Regras da verificação no SIGAA (sem rede) e aplicação dos vínculos confirmados."""
from datetime import date

import pandas as pd

from ranking_etl.pipeline import executar
from ranking_etl.verificacao import (classificar, contar_encontrados, decidir_vinculos,
                                     segmentos_por_periodo, texto_pagina)

PAG_DISC = texto_pagina("""<h3>Disciplinas Ministradas</h3><table>
<tr><td>2024.1</td></tr><tr><td>FIS0803 FÍSICA GERAL III</td><td>60h</td><td>35T12</td></tr>
<tr><td>2023.1</td></tr><tr><td>FIS0312 ELETRICIDADE</td><td>60h</td></tr></table>""")


def test_segmenta_disciplinas_por_semestre():
    b = segmentos_por_periodo(PAG_DISC)
    assert "FIS0803" in b["2024.1"] and "FIS0803" not in b["2023.1"]


def test_turma_so_conta_no_semestre_certo():
    regs = [("2024.1", "FIS0803"), ("2023.1", "FIS0803"), ("2023.1", "FIS0312")]
    assert contar_encontrados("ID_DOCENTE_SIGAA", regs, PAG_DISC) == 2


def test_titulos_e_codigos_sao_procurados_no_texto_normalizado():
    pag = texto_pagina("<td>Ação de Saúde na Escola</td><td>PVH15882-2018</td>")
    assert contar_encontrados("ACAO_EXTENSAO", ["ACAO DE SAUDE NA ESCOLA", "OUTRA ACAO"], pag) == 1
    assert contar_encontrados("ID_SERVIDOR", ["PVH15882-2018"], pag) == 1


def test_classificacao():
    assert classificar("ACAO_EXTENSAO", 8, 8, 1.0) == "CONFIRMADO"
    assert classificar("ACAO_EXTENSAO", 0, 3, 1.0) == "CONTRADITO"
    assert classificar("ACAO_EXTENSAO", 1, 3, 1.0) == "INCONCLUSIVO"      # < 80%
    assert classificar("ACAO_EXTENSAO", 0, 0, 1.0) == "INCONCLUSIVO"      # nada a conferir
    # colega de turma com nome diferente: turmas batem, mas o nome não -> não confirma
    assert classificar("ID_DOCENTE_SIGAA", 4, 4, 0.40) == "INCONCLUSIVO"
    assert classificar("ID_DOCENTE_SIGAA", 4, 4, 0.90) == "CONFIRMADO"


def test_so_vincula_quando_um_unico_candidato_confirma():
    ev = pd.DataFrame([
        dict(tipo_identificador="ACAO_EXTENSAO", valores="1,2", siape="A", resultado="CONFIRMADO", evidencia="2 de 2", data="d"),
        dict(tipo_identificador="ACAO_EXTENSAO", valores="1,2", siape="B", resultado="CONTRADITO", evidencia="0 de 2", data="d"),
        dict(tipo_identificador="ID_SERVIDOR", valores="9", siape="C", resultado="CONFIRMADO", evidencia="1 de 1", data="d"),
        dict(tipo_identificador="ID_SERVIDOR", valores="9", siape="D", resultado="CONFIRMADO", evidencia="1 de 1", data="d"),
    ])
    v = decidir_vinculos(ev)
    assert sorted(v["valor"]) == ["1", "2"] and set(v["siape"]) == {"A"}  # o 9 é ambíguo


def test_pipeline_aplica_confirmados_e_manual_prevalece(sim, tmp_path):
    xl = pd.read_excel(sim["raiz"] / "curated" / "revisao_pendencias.xlsx", sheet_name="Revisao", dtype=str)
    linha = xl[xl["Nome informado"] == "RAIMUNDO NONATO BEZERA JUNIOR"].iloc[0]
    acao, certo = linha["valores_chave"], linha["cand1_siape"]
    conf = tmp_path / "vinculos_sigaa.csv"
    pd.DataFrame([dict(tipo_identificador="ACAO_EXTENSAO", valor=acao, siape=certo,
                       evidencia="1 de 1 ações de extensão", data="2026-12-01")]).to_csv(conf, sep=";", index=False)
    ev = tmp_path / "evidencias.csv"
    pd.DataFrame([dict(tipo_identificador="ACAO_EXTENSAO", valores=acao, candidato=1, siape=certo, similaridade=0.98,
                       encontrados=1, total=1, resultado="CONFIRMADO", evidencia="1 de 1", data="d")]).to_csv(ev, sep=";", index=False)
    res = executar(sim["ins"], [20231, 20232, 20241, 20242, 20251, 20252], tmp_path / "out", None,
                   confirmados_sigaa=conf, evidencias_sigaa=ev, data_ref=date(2026, 12, 1))
    ext = res["tabelas"]["dw.fato_participacao_extensao"]
    assert (ext["metodo_vinculo"] == "CONFIRMADO_SIGAA").sum() == 1
    assert "RAIMUNDO NONATO BEZERA JUNIOR" not in set(res["tabelas"]["core.vinculo_pendente"]["nome_informado"].dropna())

    # uma decisão humana em contrário vence a confirmação automática
    man = tmp_path / "manuais.csv"
    pd.DataFrame([dict(tipo_identificador="ACAO_EXTENSAO", valor=acao, siape=sim["siape_de"]["sufixo_base"][0])]
                 ).to_csv(man, sep=";", index=False)
    res2 = executar(sim["ins"], [20231, 20232, 20241, 20242, 20251, 20252], tmp_path / "out2", None,
                    manuais=man, confirmados_sigaa=conf, gerar_revisao=False, data_ref=date(2026, 12, 1))
    ext2 = res2["tabelas"]["dw.fato_participacao_extensao"]
    assert (ext2["metodo_vinculo"] == "MANUAL").sum() == 1 and (ext2["metodo_vinculo"] == "CONFIRMADO_SIGAA").sum() == 0
