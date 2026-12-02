"""Fatos de base e indicadores brutos por docente (antes da normalização)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import (CONFIANCA_MINIMA, EXTENSAO_PESO_TIPO, EXTENSAO_SITUACOES_VALIDAS,
                     MATRICULA_STATUS_EXCLUIDOS, Metodologia)
from .identidade import CONF, Cadastro, Registro, casar_por_nome
from .limpeza import ler_csv, normalizar_texto, para_data, para_numero
from .score import mascara_populacao


def _mapa_confiavel(mapa: dict) -> dict[str, str]:
    return {k: s for k, (s, _m, c) in mapa.items() if c >= CONFIANCA_MINIMA}


# ===========================================================================
# ENSINO
# ===========================================================================
def ler_turmas(arquivos: dict[int, object]) -> pd.DataFrame:
    cols = ["id_turma", "siape", "id_componente_curricular", "ch_dedicada_periodo",
            "situacao_turma", "nivel_ensino"]
    partes = []
    for p, caminho in sorted(arquivos.items()):
        df = ler_csv(caminho, usecols=cols)
        df["sk_periodo"] = p
        partes.append(df)
    t = pd.concat(partes, ignore_index=True)
    t = t[~t["situacao_turma"].fillna("").str.upper().str.contains("EXCLU|CANCEL")]
    t["ch_dedicada_periodo"] = para_numero(t["ch_dedicada_periodo"]).fillna(0)
    return t


def contar_matriculados(arquivos: dict[int, object]) -> pd.Series:
    """Discentes DISTINTOS aptos a avaliar, por id_turma.

    O CSV tem uma linha por unidade avaliativa (colunas unidade/nota), não por aluno:
    contar linhas inflaria a turma ~2,7x. Lê em blocos (arquivos de ~70 MB).
    """
    pares = []
    excluidos = {normalizar_texto(s) for s in MATRICULA_STATUS_EXCLUIDOS}
    for caminho in arquivos.values():
        for bloco in pd.read_csv(caminho, sep=";", dtype=str, usecols=["id_turma", "discente", "descricao"],
                                 chunksize=500_000, encoding="utf-8"):
            st = bloco["descricao"].fillna("").str.strip().map(normalizar_texto)
            ok = bloco.loc[~st.isin(excluidos), ["id_turma", "discente"]]
            pares.append(ok.apply(lambda c: c.str.strip()).drop_duplicates())
    if not pares:
        return pd.Series(dtype=int)
    return pd.concat(pares).drop_duplicates().groupby("id_turma").size()


def ensino(avaliacoes: pd.DataFrame, turmas: pd.DataFrame, matriculados: pd.Series,
           reg: Registro, universo: pd.DataFrame, situacao: pd.DataFrame,
           periodos: list[int], met: Metodologia) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    siapes = set(universo["siape"])
    map_doc = _mapa_confiavel(reg.mapa("ID_DOCENTE_SIGAA"))

    av = avaliacoes.copy()
    av["sk_periodo"] = pd.to_numeric(av["ano"], errors="coerce") * 10 + pd.to_numeric(av["periodo"], errors="coerce")
    av = av[av["sk_periodo"].isin(periodos)]
    total_av = len(av)
    av["siape"] = av["id_docente"].map(map_doc)
    vinculadas = av["siape"].notna().sum()
    av = av[av["siape"].isin(siapes)].drop_duplicates(["siape", "id_turma"])
    for c in ["qtd_discentes", "postura_profissional_media", "atuacao_profissional_media",
              "autoavaliacao_aluno_media", "postura_profissional_DP", "atuacao_profissional_DP"]:
        av[c] = para_numero(av[c])

    tu = turmas[turmas["siape"].isin(siapes)]
    info_turma = tu.drop_duplicates(["siape", "id_turma"]).set_index(["siape", "id_turma"])
    f = av[["siape", "id_turma", "sk_periodo"]].copy()
    idx = pd.MultiIndex.from_frame(f[["siape", "id_turma"]])
    f["id_componente"] = info_turma["id_componente_curricular"].reindex(idx).to_numpy()
    f["ch_dedicada"] = info_turma["ch_dedicada_periodo"].reindex(idx).to_numpy()
    f["qtd_matriculados"] = f["id_turma"].map(matriculados)
    # Dicionário oficial: qtd_discentes = "Quantidade de discentes da turma" (NÃO respondentes).
    # O portal não publica respondentes; a taxa de resposta só é calculada se um dia publicar.
    f["qtd_discentes_turma"] = av["qtd_discentes"].fillna(0).astype(int).to_numpy()
    if "qtd_respondentes" in av.columns:
        resp = para_numero(av["qtd_respondentes"]).to_numpy()
        f["taxa_resposta"] = (resp / f["qtd_matriculados"]).clip(upper=1.0)
        f["_n"] = resp
    else:
        f["taxa_resposta"] = np.nan
        f["_n"] = f["qtd_discentes_turma"]
    f["media_postura"] = av["postura_profissional_media"].to_numpy()
    f["media_atuacao"] = av["atuacao_profissional_media"].to_numpy()
    f["media_autoavaliacao"] = av["autoavaliacao_aluno_media"].to_numpy()
    f["dp_postura"] = av["postura_profissional_DP"].to_numpy()
    f["dp_atuacao"] = av["atuacao_profissional_DP"].to_numpy()
    f["nota_bruta"] = f[["media_postura", "media_atuacao"]].mean(axis=1)
    f = f[f["nota_bruta"].notna()].copy()

    # evidência efetiva: tamanho da turma (teto dos respondentes); se houver taxa de
    # resposta publicada, reduzida proporcionalmente abaixo da taxa de referência
    fator = (f["taxa_resposta"] / met.taxa_resposta_referencia).clip(upper=1.0).fillna(1.0)
    f["n_efetivo"] = f["_n"] * fator

    # prior = média (ponderada pela evidência) da população de referência no período
    grupo = universo.set_index("siape")[["grupo_nivel", "grupo_id"]]
    f = f.join(grupo, on="siape")
    inst = (f.assign(w=f["nota_bruta"] * f["n_efetivo"]).groupby("sk_periodo")
            [["w", "n_efetivo"]].sum())
    prior_inst = inst["w"] / inst["n_efetivo"].replace(0, np.nan)
    f["prior_departamento"] = np.nan
    for (nivel, gid), _ in f.groupby(["grupo_nivel", "grupo_id"]):
        membros = universo.loc[mascara_populacao(universo, nivel, gid), "siape"]
        pop = f[f["siape"].isin(membros)]
        agg = (pop.assign(w=pop["nota_bruta"] * pop["n_efetivo"])
               .groupby("sk_periodo")[["w", "n_efetivo"]].sum())
        prior = (agg["w"] / agg["n_efetivo"]).where(agg["n_efetivo"] >= met.min_respondentes_prior)
        alvo = (f["grupo_nivel"] == nivel) & (f["grupo_id"] == gid)
        f.loc[alvo, "prior_departamento"] = f.loc[alvo, "sk_periodo"].map(prior)
    f["prior_departamento"] = f["prior_departamento"].fillna(f["sk_periodo"].map(prior_inst))
    k = met.k_prior
    f["nota_amortecida"] = ((f["n_efetivo"] * f["nota_bruta"] + k * f["prior_departamento"])
                            / (f["n_efetivo"] + k))

    # ------------- agregação por docente -------------
    por_doc = tu.groupby("siape").agg(qtd_turmas=("id_turma", "nunique"),
                                      ch_total=("ch_dedicada_periodo", "sum"))
    w = f["n_efetivo"].clip(lower=1)
    aval = (f.assign(_wx=w * f["nota_amortecida"], _w=w).groupby("siape")
            .agg(_wx=("_wx", "sum"), _w=("_w", "sum"), qtd_turmas_avaliadas=("id_turma", "nunique"),
                 qtd_discentes_total=("qtd_discentes_turma", "sum"),
                 prior_medio=("prior_departamento", "mean")))
    aval["ENS_AVAL"] = aval["_wx"] / aval["_w"]

    ind = universo[["siape"]].set_index("siape")
    ind = ind.join(por_doc).join(aval[["ENS_AVAL", "qtd_turmas_avaliadas", "qtd_discentes_total"]])
    ind[["qtd_turmas", "qtd_turmas_avaliadas", "qtd_discentes_total"]] = (
        ind[["qtd_turmas", "qtd_turmas_avaliadas", "qtd_discentes_total"]].fillna(0).astype(int))
    ind["ch_total"] = ind["ch_total"].fillna(0.0)

    sit = situacao.set_index("siape")
    gestao = sit["flag_cargo_gestao"].reindex(ind.index).fillna(False)
    disp = sit["semestres_disponiveis"].reindex(ind.index).fillna(len(periodos))
    ind["ENS_CARGA"] = np.where(disp > 0, ind["ch_total"] / disp.clip(lower=1), np.nan)
    ind.loc[gestao, "ENS_CARGA"] = np.nan  # gestão: carga didática não é cobrada
    sem_turma = ind["qtd_turmas"] == 0
    ind.loc[sem_turma & (disp == 0), "ENS_CARGA"] = np.nan

    # tem turma, mas nenhuma avaliação: assume a média do grupo (neutro), marcado
    prior_grupo = {}
    for (nivel, gid), sub in universo.groupby(["grupo_nivel", "grupo_id"]):
        membros = universo.loc[mascara_populacao(universo, nivel, gid), "siape"]
        pop = f[f["siape"].isin(membros)]
        tot = pop["n_efetivo"].sum()
        media = (pop["nota_bruta"] * pop["n_efetivo"]).sum() / tot if tot else np.nan
        for s in sub["siape"]:
            prior_grupo[s] = media
    imputar = ind["ENS_AVAL"].isna() & (ind["qtd_turmas"] > 0)
    ind["ens_aval_imputada"] = imputar
    ind.loc[imputar, "ENS_AVAL"] = np.array([prior_grupo.get(x, np.nan) for x in ind.index[imputar]], dtype=float)

    qualidade = {
        "avaliacoes_na_janela": int(total_av),
        "avaliacoes_vinculadas_a_siape": int(vinculadas),
        "taxa_vinculo_avaliacoes": round(vinculadas / total_av, 4) if total_av else None,
        "turmas_avaliadas_do_universo": int(len(f)),
        "turmas_com_matriculados": int(f["qtd_matriculados"].notna().sum()),
    }
    cols = ["siape", "id_turma", "sk_periodo", "id_componente", "ch_dedicada", "qtd_matriculados",
            "qtd_discentes_turma", "taxa_resposta", "media_postura", "media_atuacao",
            "media_autoavaliacao", "dp_postura", "dp_atuacao", "nota_bruta", "n_efetivo",
            "prior_departamento", "nota_amortecida"]
    return f[cols].reset_index(drop=True), ind, qualidade


# ===========================================================================
# PESQUISA
# ===========================================================================
def pesquisa(pesquisadores: pd.DataFrame, bolsistas: pd.DataFrame, grupos: pd.DataFrame,
             reg: Registro, universo: pd.DataFrame, ini_janela: pd.Timestamp,
             fim_janela: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    siapes = set(universo["siape"])
    map_serv = _mapa_confiavel(reg.mapa("ID_SERVIDOR"))

    pq = pesquisadores.copy()
    pq["siape"] = pq["id_servidor"].astype(str).map(map_serv)
    for c in ["coordenador", "internos", "externos"]:
        pq[c] = para_numero(pq[c]).fillna(0).astype(int)
    pq = pq[pq["siape"].isin(siapes)].groupby("siape")[["coordenador", "internos", "externos"]].sum()

    gp = grupos.copy()
    gp["siape"] = gp["id_coordenador"].astype(str).map(map_serv)
    coord_grupo = gp[gp["siape"].isin(siapes)].groupby("siape")["id_grupo_pesquisa"].nunique()

    carteira = universo[["siape"]].set_index("siape").join(pq).fillna(0).astype(int)
    carteira = carteira.rename(columns={"coordenador": "qtd_projetos_coordenador",
                                        "internos": "qtd_projetos_internos",
                                        "externos": "qtd_projetos_externos"})
    carteira["qtd_grupos_coordenados"] = coord_grupo.reindex(carteira.index).fillna(0).astype(int)

    bo = bolsistas.copy()
    bo["ini"] = para_data(bo["inicio"])
    bo = bo[(bo["ini"] >= ini_janela) & (bo["ini"] <= fim_janela)]
    total_ic = len(bo)
    bo["siape"] = bo["id_orientador"].astype(str).map(map_serv)
    vinc_ic = bo["siape"].notna().sum()
    bo = bo[bo["siape"].isin(siapes)].drop_duplicates(["siape", "id_discente", "cota"])
    fato_ic = bo[["siape", "id_discente", "id_projeto_pesquisa", "cota", "categoria",
                  "tipo_de_bolsa", "status"]].rename(columns={"tipo_de_bolsa": "tipo_bolsa"})
    qtd_ic = fato_ic.groupby("siape").size()

    ind = carteira.copy()
    ind["PESQ_PROJETOS"] = (ind["qtd_projetos_internos"] + ind["qtd_projetos_externos"]
                            + ind["qtd_projetos_coordenador"])
    ind["qtd_orientacoes_ic"] = qtd_ic.reindex(ind.index).fillna(0).astype(int)
    ind["PESQ_IC"] = ind["qtd_orientacoes_ic"]
    ind["PESQ_GRUPO"] = (ind["qtd_grupos_coordenados"] > 0).astype(float)

    qualidade = {
        "pesquisadores_vinculados": int(len(pq)),
        "pesquisadores_total": int(len(pesquisadores)),
        "orientacoes_ic_na_janela": int(total_ic),
        "orientacoes_ic_vinculadas": int(vinc_ic),
        "taxa_vinculo_ic": round(vinc_ic / total_ic, 4) if total_ic else None,
    }
    return carteira.reset_index(), fato_ic.reset_index(drop=True), ind, qualidade


# ===========================================================================
# EXTENSÃO
# ===========================================================================
def extensao(atividades: pd.DataFrame, cad: Cadastro, reg: Registro, universo: pd.DataFrame,
             anos: tuple[int, int]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    siapes = set(universo["siape"])
    ex = atividades.copy()
    ex["situacao_n"] = ex["situacao"].map(normalizar_texto)
    ex["ano"] = pd.to_numeric(ex["ano_projeto"], errors="coerce")
    ex = ex[ex["situacao_n"].isin(EXTENSAO_SITUACOES_VALIDAS) & ex["ano"].between(*anos)].copy()
    ex["tipo_n"] = ex["tipo_atividade"].map(normalizar_texto)
    ex["peso_tipo"] = ex["tipo_n"].map(EXTENSAO_PESO_TIPO).fillna(1).astype(int)
    ex["qtd_discentes"] = para_numero(ex["quantidade_discentes"]).fillna(0).astype(int)
    ex["publico_externo_n"] = para_numero(ex["publico_externo"]).fillna(0).astype(int)

    cache: dict[tuple, dict] = {}
    curados = {}  # ACAO_EXTENSAO: confirmados pelo SIGAA e decisões manuais (manual vence)
    for x in reg.xref:
        if x["tipo_identificador"] == "ACAO_EXTENSAO" and x["metodo_vinculo"] in ("CONFIRMADO_SIGAA", "MANUAL"):
            if x["metodo_vinculo"] == "MANUAL" or x["valor"] not in curados:
                curados[x["valor"]] = (x["siape"], x["metodo_vinculo"])
    siape_col, metodo_col, conf_col = [], [], []
    for r in ex.itertuples():
        if str(r.id_atividade) in curados:  # curadoria (humana ou SIGAA) vence a regra por nome
            s_cur, m_cur = curados[str(r.id_atividade)]
            siape_col.append(s_cur); metodo_col.append(m_cur); conf_col.append(CONF[m_cur])
            continue
        chave = (r.coordenador, r.id_unidade)
        if chave not in cache:
            cache[chave] = casar_por_nome(cad, r.coordenador, r.id_unidade)
        res = cache[chave]
        if "siape" in res:
            siape_col.append(res["siape"]); metodo_col.append(res["metodo"])
            conf_col.append(CONF[res["metodo"]])
        else:
            siape_col.append(None); metodo_col.append(None); conf_col.append(None)
            if res["motivo"] != "FORA_DO_UNIVERSO":  # TAE/aposentado coordenando: não é pendência
                reg.pendente("atividades-de-extensao", r.id_atividade, res["motivo"],
                             nome=r.coordenador, unidade=r.id_unidade,
                             candidatos=res.get("candidatos"))
    ex["siape"], ex["metodo_vinculo"], ex["confianca_vinculo"] = siape_col, metodo_col, conf_col
    total = len(ex)
    motivos_fora = sum(1 for v in cache.values() if v.get("motivo") == "FORA_DO_UNIVERSO")

    ok = ex[ex["siape"].isin(siapes) & (ex["confianca_vinculo"] >= CONFIANCA_MINIMA)]
    dim_acao = ex.drop_duplicates("id_atividade")[[
        "id_atividade", "tipo_n", "titulo", "area_tematica", "situacao_n", "data_inicio", "data_fim"]]
    dim_acao = dim_acao.rename(columns={"tipo_n": "tipo_atividade", "situacao_n": "situacao"})
    dim_acao["flag_acao_integrada"] = dim_acao["tipo_atividade"] == "PROGRAMA"
    dim_acao["data_inicio"] = para_data(dim_acao["data_inicio"]).dt.date
    dim_acao["data_fim"] = para_data(dim_acao["data_fim"]).dt.date

    fato = ok[["siape", "id_atividade", "ano", "qtd_discentes", "publico_externo_n",
               "metodo_vinculo", "confianca_vinculo", "peso_tipo"]].rename(
        columns={"publico_externo_n": "publico_externo"})
    fato = fato.drop_duplicates(["siape", "id_atividade"])
    fato.insert(2, "papel", "COORDENADOR")

    agg = fato.groupby("siape").agg(EXT_ACOES=("peso_tipo", "sum"),
                                    EXT_DISCENTES=("qtd_discentes", "sum"),
                                    qtd_acoes_extensao=("id_atividade", "nunique"),
                                    conf_media_extensao=("confianca_vinculo", "mean"))
    ind = universo[["siape"]].set_index("siape").join(agg)
    ind[["EXT_ACOES", "EXT_DISCENTES", "qtd_acoes_extensao"]] = (
        ind[["EXT_ACOES", "EXT_DISCENTES", "qtd_acoes_extensao"]].fillna(0))

    qualidade = {
        "acoes_validas_na_janela": int(total),
        "acoes_vinculadas_a_docente_do_universo": int(len(fato)),
        "taxa_vinculo_extensao": round(len(fato) / total, 4) if total else None,
        "coordenadores_distintos_nao_docentes": int(motivos_fora),
        "metodos_vinculo_extensao": fato["metodo_vinculo"].value_counts().to_dict(),
    }
    return dim_acao.reset_index(drop=True), fato.drop(columns="peso_tipo").reset_index(drop=True), ind, qualidade


# ===========================================================================
# PRESENÇA DIGITAL / TRANSPARÊNCIA
# ===========================================================================
CAMPOS_PERFIL = ["tem_descricao", "tem_formacao_texto", "tem_areas_interesse", "tem_lattes",
                 "tem_formacao_cadastrada"]


def digital(perfis: pd.DataFrame | None, universo: pd.DataFrame,
            met: Metodologia) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """perfis: uma linha por siape (ver digital.parse_portal). None = não coletado."""
    ind = universo[["siape"]].set_index("siape")
    if perfis is None or perfis.empty:
        for c in ["DIG_PERFIL", "DIG_LATTES", "DIG_CANAIS"]:
            ind[c] = np.nan
        ind["perfil_completo"] = False
        ind["lattes_meses"] = np.nan
        return pd.DataFrame(), ind, {"perfis_digitais_coletados": 0}

    p = perfis.drop_duplicates("siape", keep="last").set_index("siape").reindex(ind.index)
    coletado = p["dt_coleta"].notna()
    for c in CAMPOS_PERFIL:
        p[c] = p[c].astype("boolean").fillna(False).astype(bool)
    p["dt_coleta"] = pd.to_datetime(p["dt_coleta"])
    p["lattes_atualizacao"] = pd.to_datetime(p["lattes_atualizacao"], errors="coerce")
    meses = (p["dt_coleta"] - p["lattes_atualizacao"]).dt.days / 30.44
    escala = (met.meses_lattes_zero - meses) / (met.meses_lattes_zero - met.meses_lattes_pleno)

    ind["DIG_PERFIL"] = p[CAMPOS_PERFIL].sum(axis=1) / len(CAMPOS_PERFIL)
    ind["DIG_LATTES"] = escala.clip(0, 1).fillna(0.0)
    canais = p["canais"].fillna("").astype(str)
    ind["DIG_CANAIS"] = (canais.str.len() > 0).astype(float)
    ind["perfil_completo"] = ind["DIG_PERFIL"] == 1.0
    ind["lattes_meses"] = meses
    ind.loc[~coletado, ["DIG_PERFIL", "DIG_LATTES", "DIG_CANAIS"]] = np.nan

    linhas = []
    for s, r in p[coletado].iterrows():
        dt = r["dt_coleta"].date()
        linhas.append(dict(siape=s, fonte="SIGAA", dt_coleta=dt, perfil_encontrado=True,
                           url_perfil=f"https://sigaa.ufrn.br/sigaa/public/docente/portal.jsf?siape={s}",
                           dt_ultima_atualizacao=None,
                           metrica_valor=round(float(ind.at[s, "DIG_PERFIL"]) * 5),
                           metrica_nome="campos_preenchidos_de_5"))
        linhas.append(dict(siape=s, fonte="LATTES", dt_coleta=dt, perfil_encontrado=bool(r["tem_lattes"]),
                           url_perfil=r.get("lattes_url"),
                           dt_ultima_atualizacao=(r["lattes_atualizacao"].date()
                                                  if pd.notna(r["lattes_atualizacao"]) else None),
                           metrica_valor=None if pd.isna(meses[s]) else round(float(meses[s]), 1),
                           metrica_nome="meses_desde_atualizacao"))
        for url in filter(None, str(r.get("canais") or "").split("|")):
            fonte = ("GITHUB" if "github.com" in url else
                     "YOUTUBE" if ("youtube.com" in url or "youtu.be" in url) else "SITE")
            linhas.append(dict(siape=s, fonte=fonte, dt_coleta=dt, perfil_encontrado=True,
                               url_perfil=url, dt_ultima_atualizacao=None, metrica_valor=None,
                               metrica_nome="declarado"))
    fato = pd.DataFrame(linhas).drop_duplicates(["siape", "fonte", "dt_coleta"])
    return fato, ind, {"perfis_digitais_coletados": int(coletado.sum())}
