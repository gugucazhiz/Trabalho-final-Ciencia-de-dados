"""dim_unidade: hierarquia Departamento -> Centro e grupo de normalização.

Os departamentos não aparecem em `unidades-academicas` (só Centros e Unidades
Acadêmicas Especializadas). O centro de cada unidade é o ancestral mais
profundo, no caminho `unidades.hierarquia` ('.605.446.416.'), que é uma
unidade acadêmica.
"""
from __future__ import annotations

import pandas as pd

from .config import ID_INSTITUICAO
from .limpeza import normalizar_texto


def _caminho(hierarquia) -> list[int]:
    if not isinstance(hierarquia, str):
        return []
    return [int(x) for x in hierarquia.strip(".").split(".") if x.strip().isdigit()]


def _reconstruir_ausentes(u: pd.DataFrame, ac: pd.DataFrame, lotacoes: pd.DataFrame | None) -> pd.DataFrame:
    """O CSV `unidades` não traz várias unidades (ex.: departamentos inteiros), mas elas
    aparecem como `id_unidade_responsavel` dos filhos e nos caminhos de hierarquia."""
    conhecidas = set(u["id_unidade"])
    novas: dict[int, dict] = {}
    for r in u.itertuples():
        caminho = _caminho(r.hierarquia)
        resp = pd.to_numeric(r.id_unidade_responsavel, errors="coerce")
        if pd.notna(resp) and int(resp) not in conhecidas and int(resp) in caminho:
            i = caminho.index(int(resp))
            novas.setdefault(int(resp), dict(
                id_unidade=int(resp), nome_unidade=r.unidade_responsavel, municipio=r.municipio,
                hierarquia="." + ".".join(map(str, caminho[: i + 1])) + ".", origem="RECONSTRUIDA_HIERARQUIA"))
    for r in ac.itertuples():
        if r.id_unidade not in conhecidas and r.id_unidade not in novas:
            novas[r.id_unidade] = dict(id_unidade=r.id_unidade, nome_unidade=r.nome, sigla=r.sigla,
                                       hierarquia=None, origem="UNIDADES_ACADEMICAS")
    if lotacoes is not None:
        for r in lotacoes.drop_duplicates("id_unidade").itertuples():
            if r.id_unidade not in conhecidas and r.id_unidade not in novas:
                novas[r.id_unidade] = dict(id_unidade=r.id_unidade, nome_unidade=r.nome,
                                           hierarquia=None, origem="LOTACAO_DOCENTE")
    u = u.assign(origem="UNIDADES")
    return pd.concat([u, pd.DataFrame(list(novas.values()))], ignore_index=True) if novas else u


def construir_dim_unidade(unidades: pd.DataFrame, academicas: pd.DataFrame,
                          lotacoes: pd.DataFrame | None = None,
                          centro_hint: dict[int, int] | None = None) -> pd.DataFrame:
    """lotacoes: id_unidade, nome (lotações dos docentes).
    centro_hint: id_unidade -> id_centro observado em outro dataset (ex.: pesquisadores),
    usado só quando a hierarquia não resolve."""
    u = unidades.copy()
    u["id_unidade"] = u["id_unidade"].astype(int)
    ac = academicas.copy()
    ac["id_unidade"] = ac["id_unidade"].astype(int)
    if lotacoes is not None:
        lotacoes = lotacoes.assign(id_unidade=lotacoes["id_unidade"].astype(int))
    u = _reconstruir_ausentes(u, ac, lotacoes)
    if lotacoes is not None:  # o cadastro de docentes tem a grafia acentuada; `unidades`, não
        grafia = dict(zip(lotacoes["id_unidade"], lotacoes["nome"]))
        u["nome_unidade"] = u["id_unidade"].map(grafia).fillna(u["nome_unidade"])
    tipo_ac = dict(zip(ac["id_unidade"], ac["tipo_academica"].map(normalizar_texto)))
    nome = dict(zip(ac["id_unidade"], ac["nome"]))
    nome.update({k: v for k, v in zip(u["id_unidade"], u["nome_unidade"]) if pd.notna(v)})
    sigla = dict(zip(ac["id_unidade"], ac["sigla"]))
    sigla.update({k: v for k, v in zip(u["id_unidade"], u["sigla"]) if pd.notna(v)})
    centro_hint = {k: v for k, v in (centro_hint or {}).items() if v in tipo_ac}

    def centro_de(row) -> int | None:
        caminho = _caminho(row["hierarquia"]) or [row["id_unidade"]]
        if caminho[-1] != row["id_unidade"]:
            caminho.append(row["id_unidade"])
        for uid in reversed(caminho):
            if uid in tipo_ac:
                return uid
        return centro_hint.get(row["id_unidade"])

    def tipo_de(row) -> str:
        if row["id_unidade"] in tipo_ac:
            return tipo_ac[row["id_unidade"]]
        n = normalizar_texto(row["nome_unidade"]) or ""
        if "DEPARTAMENTO" in n:
            return "DEPARTAMENTO"
        return normalizar_texto(row.get("tipo_unidade_organizacional")) or "OUTRA"

    u["id_centro"] = u.apply(centro_de, axis=1).astype("Int64")
    u["tipo_academica"] = u.apply(tipo_de, axis=1)
    u["nome_centro"] = u["id_centro"].map(lambda c: nome.get(c) if pd.notna(c) else None)
    u["sigla_centro"] = u["id_centro"].map(lambda c: sigla.get(c) if pd.notna(c) else None)
    return u[["id_unidade", "nome_unidade", "sigla", "tipo_academica", "id_centro",
              "nome_centro", "sigla_centro", "municipio", "hierarquia", "origem"]]


def atribuir_grupos(dim: pd.DataFrame, lotacoes: pd.Series, minimo: int) -> pd.DataFrame:
    """Define, para cada unidade, a população de referência da normalização.

    lotacoes: id_unidade de lotação de cada docente do universo do ranking.
    UNIDADE se a própria unidade tem >= minimo docentes; senão CENTRO se o
    centro tem >= minimo; senão INSTITUICAO.
    """
    d = dim.copy()
    por_unidade = lotacoes.astype(int).value_counts()
    centro = dict(zip(d["id_unidade"], d["id_centro"]))
    por_centro = lotacoes.astype(int).map(centro).value_counts()

    def grupo(row):
        if por_unidade.get(row["id_unidade"], 0) >= minimo:
            return row["id_unidade"], "UNIDADE"
        c = row["id_centro"]
        if pd.notna(c) and por_centro.get(c, 0) >= minimo:
            return int(c), "CENTRO"
        return ID_INSTITUICAO, "INSTITUICAO"

    g = d.apply(grupo, axis=1, result_type="expand")
    d["id_grupo_normalizacao"] = g[0].astype(int)
    d["nivel_normalizacao"] = g[1]
    return d
