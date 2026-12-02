"""Disciplinas que cada docente lecionou na janela (para os relatos de aprovação dos estudantes).

Os relatos NÃO entram no score: esta saída só alimenta a lista de disciplinas que o estudante pode
escolher ao relatar se foi aprovado ou reprovado com aquele docente.
Usa as mesmas turmas válidas do ensino (sem excluídas e canceladas).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .limpeza import ler_varios


def ler_componentes(caminhos: list[Path] | None) -> pd.DataFrame:
    """id_componente -> código e nome. Vazio se o dataset não estiver disponível (fonte simulada)."""
    if not caminhos:
        return pd.DataFrame(columns=["id_componente", "codigo", "nome"])
    comp = ler_varios(caminhos, usecols=["id_componente", "codigo", "nome"])
    comp = comp.dropna(subset=["id_componente"]).drop_duplicates("id_componente")
    for c in ["id_componente", "codigo", "nome"]:
        comp[c] = comp[c].astype("string").str.strip()
    return comp


def disciplinas_por_docente(turmas: pd.DataFrame, componentes: pd.DataFrame, siapes: set[str]) -> dict[str, list[dict]]:
    """{siape: [{id, codigo, nome, nivel, periodos, turmas}]}, mais recentes primeiro."""
    t = turmas[turmas["siape"].isin(siapes)].dropna(subset=["id_componente_curricular"]).copy()
    t["id_componente"] = t["id_componente_curricular"].astype(str).str.strip()
    t = t.drop_duplicates(["siape", "id_turma"])
    t = t.merge(componentes, on="id_componente", how="left")
    t["nivel"] = t["nivel_ensino"].fillna("").str.strip().str.upper()

    saida: dict[str, list[dict]] = {}
    grupos = t.groupby(["siape", "id_componente"], sort=False)
    linhas = []
    for (siape, idc), g in grupos:
        periodos = sorted({int(p) for p in g["sk_periodo"]}, reverse=True)
        codigo = g["codigo"].dropna().iloc[0] if g["codigo"].notna().any() else None
        nome = g["nome"].dropna().iloc[0] if g["nome"].notna().any() else None
        niveis = [n for n in g["nivel"].unique() if n]
        linhas.append((siape, periodos[0], {
            "id": idc,
            "codigo": codigo,
            "nome": (nome or f"Componente {idc}").strip(),
            "nivel": niveis[0] if len(niveis) == 1 else ("/".join(sorted(niveis)) or None),
            "periodos": [f"{p // 10}.{p % 10}" for p in periodos],
            "turmas": int(len(g)),
        }))
    for siape, _ultimo, item in sorted(linhas, key=lambda x: (x[0], -x[1], x[2]["nome"])):
        saida.setdefault(siape, []).append(item)
    return saida
