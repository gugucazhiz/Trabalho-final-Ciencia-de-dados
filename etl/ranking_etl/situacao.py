"""Situação funcional: semestres indisponíveis e flags de exceção.

Semestre 1 = 01/jan a 30/jun, semestre 2 = 01/jul a 31/dez (aproximação do
calendário letivo, documentada na metodologia).
"""
from __future__ import annotations

import re
from itertools import product

import pandas as pd

from .config import (AUSENCIA_CAPACITACAO_REGEX, AUSENCIA_CESSAO_REGEX,
                     AUSENCIA_LICENCA_REGEX, FUNCAO_DIRECAO_CHEFIA_REGEX, FUNCAO_GESTAO_REGEX,
                     Metodologia)
from .limpeza import normalizar_texto, para_data

FLAGS = ["flag_afastado_capacitacao", "flag_licenca_prolongada", "flag_cargo_gestao",
         "flag_cedido", "flag_ingresso_recente"]


def limites_semestre(p: int) -> tuple[pd.Timestamp, pd.Timestamp]:
    ano, per = divmod(p, 10)
    if per == 1:
        return pd.Timestamp(ano, 1, 1), pd.Timestamp(ano, 6, 30)
    return pd.Timestamp(ano, 7, 1), pd.Timestamp(ano, 12, 31)


def limites_janela(periodos: list[int]) -> tuple[pd.Timestamp, pd.Timestamp]:
    return limites_semestre(min(periodos))[0], limites_semestre(max(periodos))[1]


def classificar_ausencia(tipo) -> str | None:
    t = normalizar_texto(tipo)
    if not isinstance(t, str):
        return None
    if re.search(AUSENCIA_CAPACITACAO_REGEX, t):
        return "CAPACITACAO"
    if re.search(AUSENCIA_LICENCA_REGEX, t):
        return "LICENCA"
    if re.search(AUSENCIA_CESSAO_REGEX, t):
        return "CESSAO"
    return None


def _sobreposicao_dias(ini: pd.Series, fim: pd.Series, a: pd.Timestamp, b: pd.Timestamp) -> pd.Series:
    i = ini.clip(lower=a)
    f = fim.clip(upper=b)
    return ((f - i).dt.days + 1).clip(lower=0)


def calcular_situacao(universo: pd.DataFrame, ausencias: pd.DataFrame, funcoes: pd.DataFrame,
                      periodos: list[int], met: Metodologia) -> pd.DataFrame:
    """universo: siape, vinculo, admissao. Retorna uma linha por siape com flags e semestres."""
    ini_j, fim_j = limites_janela(periodos)
    base = universo[["siape"]].drop_duplicates().set_index("siape")
    siapes = set(base.index)

    # --- ausências -> dias indisponíveis por semestre -------------------------
    au = ausencias[ausencias["siape"].isin(siapes)].copy()
    tipos = au["tipo_ausencia"].dropna().unique()
    classe = {t: classificar_ausencia(t) for t in tipos}
    au["motivo"] = au["tipo_ausencia"].map(classe)
    au = au[au["motivo"].notna()].copy()
    au["ini"] = para_data(au["inicio"])
    au["fim_d"] = para_data(au["fim"]).fillna(fim_j)  # sem fim = vigente
    au = au[au["ini"].notna() & (au["ini"] <= fim_j) & (au["fim_d"] >= ini_j)]

    indisponivel = pd.Series(0, index=base.index, dtype=int)
    motivo_flag = {"CAPACITACAO": "flag_afastado_capacitacao", "LICENCA": "flag_licenca_prolongada"}
    for f in FLAGS:
        base[f] = False
    for p in periodos:
        a, b = limites_semestre(p)
        dur = (b - a).days + 1
        dias = au.assign(d=_sobreposicao_dias(au["ini"], au["fim_d"], a, b))
        por = dias.groupby(["siape", "motivo"])["d"].sum().clip(upper=dur).unstack(fill_value=0)
        total = por.sum(axis=1).clip(upper=dur) if not por.empty else pd.Series(dtype=float)
        fora = total[total >= met.fracao_semestre_indisponivel * dur].index
        indisponivel.loc[indisponivel.index.intersection(fora)] += 1
        for motivo, flag in motivo_flag.items():
            if motivo in por.columns:
                hit = por.index[por[motivo] >= met.fracao_semestre_indisponivel * dur]
                base.loc[base.index.intersection(hit), flag] = True

    # cedido: vínculo "Cedido" ou cessão vigente no fim da janela
    vinc = universo.drop_duplicates("siape").set_index("siape")["vinculo"].map(normalizar_texto)
    cessao_vigente = au[(au["motivo"] == "CESSAO") & (au["fim_d"] >= fim_j)]["siape"].unique()
    base["flag_cedido"] = (vinc.reindex(base.index) == "CEDIDO") | base.index.isin(cessao_vigente)

    # --- gestão ---------------------------------------------------------------
    fu = funcoes[funcoes["siape"].isin(siapes)].copy()
    fu = fu[fu["sigla"].fillna("").str.strip().str.upper().str.contains(FUNCAO_GESTAO_REGEX, regex=True)]
    atividade = fu["atividade"].map(normalizar_texto).fillna("")
    fu = fu[atividade.str.contains(FUNCAO_DIRECAO_CHEFIA_REGEX, regex=True)]
    fu["ini"] = para_data(fu["inicio"])
    fu["fim_d"] = para_data(fu["fim"]).fillna(fim_j)
    fu = fu[fu["ini"].notna()]
    fu["d"] = _sobreposicao_dias(fu["ini"], fu["fim_d"], ini_j, fim_j)
    dias_gestao = fu.groupby("siape")["d"].sum().clip(upper=(fim_j - ini_j).days + 1)
    base["dias_gestao"] = dias_gestao.reindex(base.index).fillna(0).astype(int)
    base["flag_cargo_gestao"] = base["dias_gestao"] >= met.dias_minimos_gestao

    # --- ingresso recente -------------------------------------------------------
    adm = para_data(universo.drop_duplicates("siape").set_index("siape")["admissao"])
    corte = fim_j - pd.DateOffset(years=met.anos_ingresso_recente)
    base["flag_ingresso_recente"] = (adm.reindex(base.index) > corte).fillna(False)
    base["data_admissao"] = adm.reindex(base.index)

    base["semestres_janela"] = len(periodos)
    base["semestres_indisponiveis"] = indisponivel.reindex(base.index).fillna(0).astype(int)
    base["semestres_disponiveis"] = base["semestres_janela"] - base["semestres_indisponiveis"]
    base["flag_elegivel_ranking"] = ~base["flag_cedido"]
    base["sk_situacao"] = base.apply(sk_situacao, axis=1)
    return base.reset_index()


def sk_situacao(row) -> int:
    """Chave da junk dimension = bitmask das 5 flags + 1."""
    return 1 + sum(int(bool(row[f])) << i for i, f in enumerate(FLAGS))


def construir_dim_situacao() -> pd.DataFrame:
    rotulos = {
        "flag_afastado_capacitacao": "afastado p/ capacitação",
        "flag_licenca_prolongada": "licença prolongada",
        "flag_cargo_gestao": "direção/chefia",
        "flag_cedido": "cedido (inelegível)",
        "flag_ingresso_recente": "ingresso recente",
    }
    linhas = []
    for combo in product([False, True], repeat=len(FLAGS)):
        row = dict(zip(FLAGS, combo))
        row["sk_situacao"] = sk_situacao(row)
        row["flag_elegivel_ranking"] = not row["flag_cedido"]
        ativos = [rotulos[f] for f in FLAGS if row[f]]
        row["descricao"] = ", ".join(ativos) if ativos else "regular"
        linhas.append(row)
    cols = ["sk_situacao"] + FLAGS + ["flag_elegivel_ranking", "descricao"]
    return pd.DataFrame(linhas)[cols].sort_values("sk_situacao").reset_index(drop=True)
