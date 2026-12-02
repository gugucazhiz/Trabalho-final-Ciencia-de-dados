"""Cálculo do score: transformação -> winsorização -> Min-Max por grupo -> pesos.

Toda conta intermediária é devolvida (fato_score_componente e
fato_estatistica_grupo) para que a nota de qualquer docente possa ser refeita
à mão a partir da base publicada.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import DIMENSOES, FAIXAS, INDICADORES, Metodologia


def mascara_populacao(universo: pd.DataFrame, nivel: str, gid: int) -> pd.Series:
    """Docentes que compõem a população de referência de um grupo de normalização."""
    if nivel == "UNIDADE":
        return universo["id_unidade_lotacao"] == gid
    if nivel == "CENTRO":
        return universo["id_centro"] == gid
    return pd.Series(True, index=universo.index)


def transformar(valores: pd.Series, tipo: str) -> pd.Series:
    if tipo == "LOG1P":
        return np.log1p(valores.astype(float))
    return valores.astype(float)


def normalizar_minmax(v: float, lo: float, hi: float) -> float:
    """Min-Max 0–100 com winsorização já embutida em lo/hi.

    Grupo degenerado (lo == hi): acima do patamar = 100, abaixo = 0, igual = 0 se o
    patamar for zero (ninguém produziu) ou 50 se todos empataram num valor positivo.
    """
    if np.isnan(v):
        return np.nan
    if hi > lo:
        return float(np.clip((v - lo) / (hi - lo), 0, 1) * 100)
    if v > hi:
        return 100.0
    if v < lo:
        return 0.0
    return 0.0 if hi == 0 else 50.0


def normalizar_indicadores(brutos: pd.DataFrame, universo: pd.DataFrame,
                           met: Metodologia) -> tuple[pd.DataFrame, pd.DataFrame]:
    """brutos: index=siape, uma coluna por código de indicador.

    Retorna (componentes em formato longo, estatísticas por grupo).
    Só docentes elegíveis formam a população de referência.
    """
    u = universo.set_index("siape")
    elegiveis = u.index[u["flag_elegivel_ranking"]]
    comp, stats = [], []
    for ind in INDICADORES:
        if ind.codigo not in brutos:
            continue
        bruto = brutos[ind.codigo].reindex(u.index).astype(float)
        tratado = transformar(bruto, ind.transformacao)
        for (nivel, gid), membros in u.groupby(["grupo_nivel", "grupo_id"]).groups.items():
            pop_mask = mascara_populacao(universo, nivel, gid)
            pop = universo.loc[pop_mask, "siape"]
            pop = pop[pop.isin(elegiveis)]
            vals = tratado.reindex(pop).dropna()
            if vals.empty:
                lo = hi = np.nan
            else:
                lo = float(vals.quantile(met.winsor_inferior))
                hi = float(vals.quantile(met.winsor_superior))
            stats.append(dict(id_grupo_normalizacao=int(gid), nivel_normalizacao=nivel,
                              codigo=ind.codigo, qtd_docentes=int(len(vals)),
                              minimo=float(vals.min()) if len(vals) else None,
                              maximo=float(vals.max()) if len(vals) else None,
                              media=float(vals.mean()) if len(vals) else None,
                              p05=lo if len(vals) else None, p95=hi if len(vals) else None))
            # ninguém da população tem o indicador: o dado não cobre o grupo -> não observado
            nao_observado = len(vals) > 0 and float(vals.max()) == 0.0
            for s in membros:
                v = tratado.get(s, np.nan)
                if np.isnan(lo) or nao_observado:
                    norm = np.nan
                else:
                    norm = normalizar_minmax(v, lo, hi)
                comp.append(dict(siape=s, codigo=ind.codigo, dimensao=ind.dimensao,
                                 peso_na_dimensao=ind.peso_na_dimensao,
                                 valor_bruto=bruto.get(s, np.nan), valor_tratado=v,
                                 grupo_min=lo, grupo_max=hi, valor_normalizado=norm))
    componentes = pd.DataFrame(comp)
    est = pd.DataFrame(stats).drop_duplicates(["id_grupo_normalizacao", "nivel_normalizacao", "codigo"])
    return componentes, est


def compor_score(componentes: pd.DataFrame, met: Metodologia) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Notas por dimensão, pesos efetivos, score final e contribuição de cada indicador."""
    c = componentes.copy()
    valido = c["valor_normalizado"].notna()
    c["_wx"] = np.where(valido, c["peso_na_dimensao"] * c["valor_normalizado"], 0.0)
    c["_w"] = np.where(valido, c["peso_na_dimensao"], 0.0)
    dim = c.groupby(["siape", "dimensao"])[["_wx", "_w"]].sum()
    dim["nota"] = (dim["_wx"] / dim["_w"]).where(dim["_w"] > 0)
    notas = dim["nota"].unstack("dimensao").reindex(columns=list(DIMENSOES))

    pesos = pd.Series(met.pesos)
    disponivel = notas.notna()
    soma = disponivel.mul(pesos, axis=1).sum(axis=1)
    pesos_ef = disponivel.mul(pesos, axis=1).div(soma.replace(0, np.nan), axis=0).fillna(0.0)
    score = (notas.fillna(0) * pesos_ef).sum(axis=1).where(soma > 0)

    out = pd.DataFrame(index=notas.index)
    for d in DIMENSOES:
        out[f"n_{d.lower()}"] = notas[d].round(2)
        out[f"peso_ef_{d.lower()}"] = pesos_ef[d].round(3)
    out["score_final"] = score.round(2)

    # contribuição em pontos: peso_ef_dim * (peso_ind / soma pesos válidos da dimensão) * norm
    c = c.join(dim["_w"].rename("_wdim"), on=["siape", "dimensao"])
    pe = pesos_ef.stack().rename("_pe")
    pe.index.names = ["siape", "dimensao"]
    c = c.join(pe, on=["siape", "dimensao"])
    c["contribuicao_pontos"] = np.where(
        valido, c["_pe"] * c["peso_na_dimensao"] / c["_wdim"] * c["valor_normalizado"], np.nan)
    c["contribuicao_pontos"] = c["contribuicao_pontos"].round(2)
    return out, c.drop(columns=["_wx", "_w", "_wdim", "_pe"])


def aplicar_bonus_gestao(df: pd.DataFrame, met: Metodologia) -> pd.DataFrame:
    """score_final = min(100, score_base + bônus em pontos) para quem tem flag de direção/chefia.

    O bônus fica numa coluna própria: a soma das contribuições dos indicadores continua
    igual a score_base, e score_final = score_base + bonus_gestao.
    """
    out = df.copy()
    out["score_base"] = out["score_final"]
    alvo = out["flag_cargo_gestao"].fillna(False).astype(bool) & out["score_base"].notna()
    com_bonus = (out["score_base"] + met.bonus_gestao).clip(upper=100)
    out["bonus_gestao"] = np.where(alvo, (com_bonus - out["score_base"]).round(2), 0.0)
    out.loc[out["score_base"].isna(), "bonus_gestao"] = np.nan
    out["score_final"] = (out["score_base"] + out["bonus_gestao"]).round(2)
    return out


def estrelas(score: pd.Series) -> pd.Series:
    def f(s):
        if pd.isna(s):
            return np.nan
        for n, _rot, lo, hi in FAIXAS:
            if lo <= s < hi:
                return n
        return np.nan
    return score.map(f)


def rotulo_faixa(n) -> str | None:
    for e, rot, *_ in FAIXAS:
        if e == n:
            return rot
    return None


def posicoes(df: pd.DataFrame) -> pd.DataFrame:
    """Ranking geral e por unidade (empates dividem a posição; inelegíveis = NULL)."""
    out = df.copy()
    ok = out["flag_elegivel_ranking"] & out["score_final"].notna()
    out["posicao_geral"] = out.loc[ok, "score_final"].rank(method="min", ascending=False)
    out["posicao_unidade"] = (out.loc[ok].groupby("id_unidade_lotacao")["score_final"]
                              .rank(method="min", ascending=False))
    out["percentil_geral"] = (out.loc[ok, "score_final"].rank(pct=True, method="max") * 100).round(2)
    for c in ["posicao_geral", "posicao_unidade"]:
        out[c] = out[c].astype("Int64")
    return out


def indice_confianca(df: pd.DataFrame) -> pd.Series:
    """0–1: quanta evidência sustenta a nota.

    Média de: cobertura de dimensões (n/4); volume de discentes nas turmas avaliadas
    (cheio a partir de 60 na janela), se Ensino conta; confiança média dos vínculos de extensão, se houver.
    """
    cobertura = df[[f"n_{d.lower()}" for d in DIMENSOES]].notna().sum(axis=1) / len(DIMENSOES)
    partes = [cobertura]
    resp = (df["qtd_discentes_total"] / 60).clip(upper=1).where(df["n_ensino"].notna())
    partes.append(resp)
    partes.append(df.get("conf_media_extensao"))
    m = pd.concat([p for p in partes if p is not None], axis=1)
    return m.mean(axis=1, skipna=True).round(3)


def selos(df: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por (siape, código do selo). Critérios em config.SELOS."""
    regras = {
        "DESTAQUE_ENSINO": (df["n_ensino"] >= 90) & (df["qtd_discentes_total"] >= 30),
        "DESTAQUE_PESQUISA": df["n_pesquisa"] >= 90,
        "DESTAQUE_EXTENSAO": df["n_extensao"] >= 90,
        "TRIPE_UNIVERSITARIO": (df["n_ensino"] >= 60) & (df["n_pesquisa"] >= 60) & (df["n_extensao"] >= 60),
        "FORMADOR_CIENTISTAS": df["qtd_orientacoes_ic"] >= 5,
        "PERFIL_TRANSPARENTE": df["perfil_completo"].fillna(False).astype(bool)
                               & (df["lattes_meses"] <= 6),
        "INGRESSO_RECENTE": df["flag_ingresso_recente"].astype(bool),
        "GESTAO": df["flag_cargo_gestao"].astype(bool),
    }
    linhas = []
    for codigo, mask in regras.items():
        mask = mask.fillna(False).astype(bool) & df["flag_elegivel_ranking"]
        linhas += [{"siape": s, "codigo": codigo} for s in df.loc[mask, "siape"]]
    return pd.DataFrame(linhas, columns=["siape", "codigo"])
