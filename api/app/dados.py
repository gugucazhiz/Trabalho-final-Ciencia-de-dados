"""Carrega o ranking público do ciclo (gerado pelo ETL) uma vez, em memória.

A API só lê `ranking_publico.json(.gz)`: ranking, notas, selos e decomposição.
Curadoria, pendências e dados brutos nunca entram aqui.
"""
from __future__ import annotations

import gzip
import json
import os
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

DIR_PADRAO = Path(__file__).resolve().parent.parent / "dados"
DIMENSOES = ("ensino", "pesquisa", "extensao", "digital")


def sem_acento(s: str) -> str:
    nfd = unicodedata.normalize("NFD", s)
    return "".join(c for c in nfd if not unicodedata.combining(c)).lower()


def _ler_json(caminho: Path):
    if caminho.suffix == ".gz":
        with gzip.open(caminho, "rt", encoding="utf-8") as f:
            return json.load(f)
    return json.loads(caminho.read_text(encoding="utf-8"))


def _achar(diretorio: Path, nome: str) -> Path:
    for c in (diretorio / f"{nome}.gz", diretorio / nome):
        if c.exists():
            return c
    raise FileNotFoundError(f"{nome}(.gz) não encontrado em {diretorio}")


@dataclass
class Base:
    metadados: dict
    docentes: list[dict]
    por_siape: dict[str, dict] = field(default_factory=dict)
    busca: dict[str, str] = field(default_factory=dict)  # siape -> nome sem acento
    disciplinas: dict[str, list[dict]] = field(default_factory=dict)  # siape -> disciplinas lecionadas
    componentes: dict[str, dict] = field(default_factory=dict)  # id -> {id, codigo, nome, siapes}

    @classmethod
    def carregar(cls, diretorio: Path | None = None) -> "Base":
        diretorio = Path(diretorio or os.environ.get("DADOS_DIR") or DIR_PADRAO)
        doc = _ler_json(_achar(diretorio, "ranking_publico.json"))
        base = cls(metadados=doc["metadados"], docentes=doc["docentes"])
        base.por_siape = {d["siape"]: d for d in base.docentes}
        base.busca = {d["siape"]: sem_acento(d["nome"]) for d in base.docentes}
        try:
            base.disciplinas = _ler_json(_achar(diretorio, "disciplinas.json"))
        except FileNotFoundError:
            base.disciplinas = {}
        for siape, lista in base.disciplinas.items():
            for disc in lista:
                c = base.componentes.setdefault(disc["id"], {
                    "id": disc["id"], "codigo": disc["codigo"], "nome": disc["nome"], "siapes": set(),
                    "_busca": sem_acento(f"{disc['codigo'] or ''} {disc['nome']}"),
                })
                c["siapes"].add(siape)
        return base


def resumo(d: dict) -> dict:
    """Docente sem a decomposição (`componentes`), para listagens."""
    return {k: v for k, v in d.items() if k != "componentes"}
