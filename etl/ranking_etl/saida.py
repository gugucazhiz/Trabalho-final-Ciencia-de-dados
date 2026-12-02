"""Escrita da base curada: uma tabela CSV por tabela do DDL + JSON para a web.

As colunas de cada CSV seguem exatamente o DDL (sql/001_schema_dw.sql); o teste
tests/test_contrato_ddl.py garante isso.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from .config import FAIXAS, INDICADORES, SELOS, Metodologia

_PARTICULAS = {"de", "da", "do", "das", "dos", "e", "di", "du", "del", "van", "von"}


def nome_exibicao(nome: str) -> str:
    palavras = str(nome).strip().lower().split()
    return " ".join(p if (i and p in _PARTICULAS) else p.capitalize() for i, p in enumerate(palavras))


def hash_atributos(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    texto = df[cols].astype(object).where(df[cols].notna(), "").astype(str)
    concat = texto.agg("|".join, axis=1)
    return concat.map(lambda s: hashlib.md5(s.encode("utf-8")).hexdigest())


ATRIBUTOS_SCD2 = ["nome", "formacao", "categoria", "classe_funcional", "vinculo",
                  "regime_trabalho", "sk_unidade_lotacao"]


def aplicar_scd2(anterior: pd.DataFrame | None, atual: pd.DataFrame, data_ref: date) -> pd.DataFrame:
    """Dimensão de docente tipo 2: fecha versões cujos atributos mudaram."""
    atual = atual.copy()
    atual["hash_atributos"] = hash_atributos(atual, ATRIBUTOS_SCD2)
    fim_aberto = date(9999, 12, 31)
    if anterior is None or anterior.empty:
        atual["sk_docente"] = np.arange(1, len(atual) + 1)
        atual["valido_de"], atual["valido_ate"], atual["registro_atual"] = data_ref, fim_aberto, True
        return atual
    ant = anterior.copy().astype({"valido_de": str, "valido_ate": str})
    ant["siape"] = ant["siape"].astype(str)
    ant["registro_atual"] = ant["registro_atual"].astype(str).str.lower().isin(["true", "1"])
    vigentes = ant[ant["registro_atual"]].set_index("siape")
    proximo = int(ant["sk_docente"].max()) + 1
    novas, fechar = [], set()
    for r in atual.itertuples(index=False):
        row = r._asdict()
        v = vigentes.loc[row["siape"]] if row["siape"] in vigentes.index else None
        if v is not None and v["hash_atributos"] == row["hash_atributos"]:
            continue
        if v is not None:
            fechar.add(row["siape"])
        row.update(sk_docente=proximo, valido_de=data_ref, valido_ate=fim_aberto, registro_atual=True)
        proximo += 1
        novas.append(row)
    sumiram = set(vigentes.index) - set(atual["siape"])
    fechar |= sumiram
    m = ant["registro_atual"] & ant["siape"].isin(fechar)
    ant.loc[m, "registro_atual"] = False
    ant.loc[m, "valido_ate"] = (pd.Timestamp(data_ref) - pd.Timedelta(days=1)).date().isoformat()
    return pd.concat([ant, pd.DataFrame(novas)], ignore_index=True)


def _limpar_json(obj):
    if isinstance(obj, dict):
        return {str(k) if not isinstance(k, str) else k: _limpar_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_limpar_json(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        return None if (obj is None or math.isnan(obj)) else round(float(obj), 4)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, datetime, date)):
        return obj.isoformat()[:10]
    if obj is pd.NA or obj is pd.NaT:
        return None
    return obj


def escrever_tabelas(tabelas: dict[str, pd.DataFrame], destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, df in tabelas.items():
        df.to_csv(destino / f"{nome}.csv", index=False, encoding="utf-8")


def tabelas_metodologia(met: Metodologia) -> dict[str, pd.DataFrame]:
    dim_met = pd.DataFrame([dict(
        sk_metodologia=1, versao=met.versao, peso_ensino=met.pesos["ENSINO"],
        peso_pesquisa=met.pesos["PESQUISA"], peso_extensao=met.pesos["EXTENSAO"],
        peso_digital=met.pesos["DIGITAL"], k_prior_bayesiano=met.k_prior,
        taxa_resposta_referencia=met.taxa_resposta_referencia,
        min_respondentes_prior=met.min_respondentes_prior,
        bonus_gestao=met.bonus_gestao,
        min_docentes_grupo=met.min_docentes_grupo, percentil_winsor_inf=met.winsor_inferior,
        percentil_winsor_sup=met.winsor_superior, janela_anos=met.janela_anos,
        publicada_em=met.publicada_em, url_documentacao="docs/02-metodologia.md")])
    faixas = pd.DataFrame([dict(sk_faixa=i, sk_metodologia=1, estrelas=e, rotulo=r,
                                score_min=lo, score_max=hi)
                           for i, (e, r, lo, hi) in enumerate(FAIXAS, 1)])
    indicadores = pd.DataFrame([dict(sk_indicador=i.sk, codigo=i.codigo, dimensao=i.dimensao,
                                     nome=i.nome, descricao=i.descricao,
                                     peso_na_dimensao=i.peso_na_dimensao, sk_metodologia=1,
                                     dataset_fonte=i.dataset_fonte, transformacao=i.transformacao)
                                for i in INDICADORES])
    selos = pd.DataFrame([dict(sk_selo=s, codigo=c, nome=n, criterio=cr, icone=ic)
                          for s, c, n, cr, ic in SELOS])
    fontes = pd.DataFrame([
        dict(sk_fonte=1, codigo="SIGAA", metodo_coleta="PAGINA_PUBLICA",
             observacao="Campos públicos do portal do docente."),
        dict(sk_fonte=2, codigo="LATTES", metodo_coleta="PAGINA_PUBLICA",
             observacao="Link e data de atualização, lidos da página pública do SIGAA."),
        dict(sk_fonte=3, codigo="GITHUB", metodo_coleta="AUTODECLARADO",
             observacao="Link declarado pelo docente no SIGAA/Lattes."),
        dict(sk_fonte=4, codigo="YOUTUBE", metodo_coleta="AUTODECLARADO",
             observacao="Link declarado pelo docente no SIGAA/Lattes."),
        dict(sk_fonte=5, codigo="SITE", metodo_coleta="AUTODECLARADO",
             observacao="Página pessoal declarada no Lattes."),
    ])
    return {"dim_metodologia": dim_met, "dim_faixa_classificacao": faixas,
            "dim_indicador": indicadores, "dim_selo": selos, "dim_fonte_digital": fontes}


def json_publico(ranking: pd.DataFrame, componentes: pd.DataFrame, selos: pd.DataFrame,
                 metadados: dict) -> dict:
    """Documento único consumido pela aplicação web (Etapa 3)."""
    comp = {s: g for s, g in componentes.groupby("siape")}
    sel = selos.groupby("siape")["codigo"].apply(list).to_dict()
    docentes = []
    for r in ranking.to_dict("records"):
        s = r["siape"]
        c = comp.get(s)
        docentes.append({
            "siape": s, "nome": r["nome_exibicao"], "formacao": r.get("formacao"),
            "unidade": {"id": r["id_unidade_lotacao"], "nome": r.get("nome_unidade"),
                        "sigla": r.get("sigla")},
            "centro": {"id": r.get("id_centro"), "nome": r.get("nome_centro"),
                       "sigla": r.get("sigla_centro")},
            "normalizacao": {"nivel": r["grupo_nivel"], "id_grupo": r["grupo_id"]},
            "score": r["score_final"], "score_base": r["score_base"], "bonus_gestao": r["bonus_gestao"],
            "estrelas": r["estrelas"], "classificacao": r["classificacao"],
            "posicao_geral": r["posicao_geral"], "posicao_unidade": r["posicao_unidade"],
            "percentil": r["percentil_geral"],
            "notas": {d: r[f"n_{d}"] for d in ("ensino", "pesquisa", "extensao", "digital")},
            "pesos_efetivos": {d: r[f"peso_ef_{d}"] for d in ("ensino", "pesquisa", "extensao", "digital")},
            "flags": {k: bool(r[k]) for k in ("flag_afastado_capacitacao", "flag_licenca_prolongada",
                                              "flag_cargo_gestao", "flag_cedido", "flag_ingresso_recente")},
            "elegivel": bool(r["flag_elegivel_ranking"]),
            "selos": sel.get(s, []),
            "confianca": r["indice_confianca"],
            "resumo": {"turmas": r["qtd_turmas"], "turmas_avaliadas": r["qtd_turmas_avaliadas"],
                       "discentes_avaliadores": r["qtd_discentes_total"],
                       "semestres_disponiveis": r["semestres_disponiveis"],
                       "projetos_pesquisa": r["PESQ_PROJETOS"], "orientacoes_ic": r["qtd_orientacoes_ic"],
                       "acoes_extensao": r["qtd_acoes_extensao"]},
            "url_sigaa": f"https://sigaa.ufrn.br/sigaa/public/docente/portal.jsf?siape={s}",
            "componentes": [] if c is None else [
                {"codigo": x["codigo"], "dimensao": x["dimensao"], "valor_bruto": x["valor_bruto"],
                 "valor_tratado": x["valor_tratado"], "grupo_min": x["grupo_min"],
                 "grupo_max": x["grupo_max"], "normalizado": x["valor_normalizado"],
                 "peso_na_dimensao": x["peso_na_dimensao"], "pontos": x["contribuicao_pontos"],
                 "observacao": x["observacao"]}
                for x in c.to_dict("records")],
        })
    docentes.sort(key=lambda d: (d["posicao_geral"] is None or pd.isna(d["posicao_geral"]),
                                 d["posicao_geral"] if d["posicao_geral"] is not None
                                 and not pd.isna(d["posicao_geral"]) else 0, d["nome"]))
    return _limpar_json({"metadados": metadados, "docentes": docentes})


def escrever_json(obj: dict, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def escrever_json_web(doc: dict, destino: Path) -> None:
    """Para a web: índice leve (sem decomposição) + um detalhe por docente, sob demanda."""
    resumo = {"metadados": doc["metadados"],
              "docentes": [{k: v for k, v in d.items() if k != "componentes"} for d in doc["docentes"]]}
    escrever_json(resumo, destino / "web" / "ranking_resumo.json")
    for d in doc["docentes"]:
        escrever_json(d, destino / "web" / "docentes" / f"{d['siape']}.json")


def agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def colunas_ddl(ddl: str) -> dict[str, list[str]]:
    """Extrai {tabela: [colunas]} dos CREATE TABLE do DDL (usado no teste de contrato)."""
    saida = {}
    for m in re.finditer(r"CREATE TABLE (\w+)\.(\w+) \((.*?)\n\);", ddl, re.S):
        cols = []
        for linha in m.group(3).splitlines():
            linha = linha.strip()
            if not linha or linha.startswith(("--", "PRIMARY", "UNIQUE", "CHECK", "FOREIGN",
                                              "CONSTRAINT", ")")):
                continue
            nome = linha.split()[0]
            if re.match(r"^[a-z_][a-z0-9_]*$", nome):
                cols.append(nome)
        saida[m.group(2)] = cols
    return saida
