"""API REST do Ranking dos Docentes da UFRN (somente leitura)."""
from __future__ import annotations

import os
import statistics
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse
from pydantic import Field

from .dados import DIMENSOES, Base, resumo, sem_acento

Ordem = Literal["score", "ensino", "pesquisa", "extensao", "digital", "nome"]
SITUACOES = {
    "flag_cargo_gestao": "Direção/chefia",
    "flag_licenca_prolongada": "Licença",
    "flag_afastado_capacitacao": "Afastamento p/ capacitação",
    "flag_ingresso_recente": "Ingresso recente",
    "flag_cedido": "Cedido (fora do ranking)",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.base = Base.carregar()
    yield


app = FastAPI(
    title="Ranking dos Docentes da UFRN — API",
    version="1.0.0",
    description=(
        "API somente leitura com o ranking público dos docentes da UFRN, calculado a partir dos "
        "dados abertos do dados.ufrn.br e das páginas públicas do SIGAA. As notas são relativas "
        "ao departamento de lotação. Metodologia completa em `/metodologia`."
    ),
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",")],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def base(request: Request) -> Base:
    return request.app.state.base


def _ordenar(lista: list[dict], ordem: str) -> list[dict]:
    """Elegíveis antes; NULL ("não se aplica") no fim; empate desfeito pelo nome."""
    def chave(d):
        if ordem == "nome":
            return (0, 0, sem_acento(d["nome"]))
        v = d["score"] if ordem == "score" else (d.get("notas") or {}).get(ordem)
        return (0 if d["elegivel"] else 1, 1 if v is None else 0, -(v or 0), sem_acento(d["nome"]))
    return sorted(lista, key=chave)


def _filtrar(b: Base, q, centro, unidade, estrelas, selo, situacao, elegivel) -> list[dict]:
    termo = sem_acento(q.strip()) if q else ""
    est = set(estrelas or [])
    saida = []
    for d in b.docentes:
        if elegivel is not None and d["elegivel"] != elegivel:
            continue
        if termo and termo not in b.busca[d["siape"]] and termo not in d["siape"]:
            continue
        if centro is not None and d["centro"].get("id") != centro:
            continue
        if unidade is not None and d["unidade"].get("id") != unidade:
            continue
        if est and d.get("estrelas") not in est:
            continue
        if selo and selo.upper() not in d["selos"]:
            continue
        if situacao and not d["flags"].get(situacao):
            continue
        saida.append(d)
    return saida


def _estatisticas(lista: list[dict]) -> dict:
    eleg = [d for d in lista if d["elegivel"] and d["score"] is not None]
    scores = [d["score"] for d in eleg]
    dist = {str(e): 0 for e in range(5, 0, -1)}
    for d in eleg:
        if d.get("estrelas"):
            dist[str(d["estrelas"])] += 1
    medias = {}
    for dim in DIMENSOES:
        vs = [d["notas"][dim] for d in eleg if d["notas"].get(dim) is not None]
        medias[dim] = round(statistics.fmean(vs), 2) if vs else None
    return {
        "total": len(lista),
        "elegiveis": len(eleg),
        "score_mediana": round(statistics.median(scores), 2) if scores else None,
        "score_media": round(statistics.fmean(scores), 2) if scores else None,
        "pct_4_5_estrelas": round(100 * (dist["4"] + dist["5"]) / len(eleg), 1) if eleg else None,
        "distribuicao_estrelas": dist,
        "media_por_dimensao": medias,
    }


# ---------------------------------------------------------------- raiz e ciclo
@app.get("/", include_in_schema=False)
def raiz():
    return RedirectResponse("/docs")


@app.get("/health", tags=["Sistema"])
def health(request: Request):
    b = base(request)
    return {"status": "ok", "ciclo": b.metadados["sk_ciclo"], "docentes": len(b.docentes)}


@app.get("/ciclo", tags=["Ciclo"], summary="Metadados do ciclo de apuração")
def ciclo(request: Request):
    m = base(request).metadados
    return {k: m[k] for k in ("ciclo", "sk_ciclo", "periodos", "janela", "gerado_em", "fonte")}


@app.get("/metodologia", tags=["Ciclo"], summary="Pesos, faixas de estrelas, indicadores e selos")
def metodologia(request: Request):
    m = base(request).metadados
    return {
        "metodologia": m["metodologia"],
        "faixas": m["faixas"],
        "indicadores": m["indicadores"],
        "selos": m["selos"],
        "situacoes": [{"chave": k, "rotulo": v} for k, v in SITUACOES.items()],
    }


@app.get("/qualidade", tags=["Ciclo"], summary="Relatório de qualidade (vínculos, pendências, flags)")
def qualidade(request: Request):
    return base(request).metadados.get("qualidade", {})


# ---------------------------------------------------------------- docentes
@app.get("/docentes", tags=["Docentes"], summary="Lista o ranking com filtros, ordenação e paginação")
def listar_docentes(
    request: Request,
    q: str | None = Query(None, description="Busca por nome (sem acento) ou SIAPE"),
    centro: int | None = Query(None, description="id do centro"),
    unidade: int | None = Query(None, description="id do departamento/unidade"),
    estrelas: list[Annotated[int, Field(ge=1, le=5)]] | None = Query(None, description="Repita para várias: ?estrelas=4&estrelas=5"),
    selo: str | None = Query(None, description="Código do selo, ex.: TRIPE_UNIVERSITARIO"),
    situacao: Literal[tuple(SITUACOES)] | None = Query(None, description="Flag de situação funcional"),
    elegivel: bool | None = Query(None, description="false lista os cedidos (fora da ordenação)"),
    ordem: Ordem = Query("score"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    b = base(request)
    lista = _ordenar(_filtrar(b, q, centro, unidade, estrelas, selo, situacao, elegivel), ordem)
    return {
        "total": len(lista),
        "limit": limit,
        "offset": offset,
        "itens": [resumo(d) for d in lista[offset : offset + limit]],
    }


@app.get("/docentes/estatisticas", tags=["Docentes"], summary="Resumo da seleção filtrada")
def estatisticas_docentes(
    request: Request,
    q: str | None = None,
    centro: int | None = None,
    unidade: int | None = None,
    selo: str | None = None,
    situacao: Literal[tuple(SITUACOES)] | None = None,
):
    b = base(request)
    return _estatisticas(_filtrar(b, q, centro, unidade, None, selo, situacao, None))


@app.get("/docentes/{siape}", tags=["Docentes"], summary="Docente com a decomposição completa da nota")
def obter_docente(request: Request, siape: str):
    d = base(request).por_siape.get(siape)
    if d is None:
        raise HTTPException(404, f"SIAPE {siape} não encontrado no ciclo")
    return d


# ---------------------------------------------------------------- unidades
def _agrupar(b: Base, campo: str, centro: int | None = None) -> list[dict]:
    grupos: dict[int, dict] = {}
    for d in b.docentes:
        u = d[campo]
        if u.get("id") is None or (centro is not None and d["centro"].get("id") != centro):
            continue
        g = grupos.setdefault(u["id"], {"id": u["id"], "nome": u["nome"], "sigla": u.get("sigla"), "_d": []})
        if campo == "unidade":
            g["centro"] = d["centro"]
        g["_d"].append(d)
    saida = []
    for g in grupos.values():
        docs = g.pop("_d")
        g["estatisticas"] = _estatisticas(docs)
        saida.append(g)
    return sorted(saida, key=lambda g: sem_acento(g["sigla"] or g["nome"]))


@app.get("/centros", tags=["Unidades"], summary="Centros com estatísticas")
def listar_centros(request: Request):
    return _agrupar(base(request), "centro")


@app.get("/centros/{id_centro}", tags=["Unidades"], summary="Centro com seus departamentos")
def obter_centro(request: Request, id_centro: int):
    b = base(request)
    c = next((g for g in _agrupar(b, "centro") if g["id"] == id_centro), None)
    if c is None:
        raise HTTPException(404, f"Centro {id_centro} não encontrado")
    c["unidades"] = _agrupar(b, "unidade", centro=id_centro)
    return c


@app.get("/unidades", tags=["Unidades"], summary="Departamentos/unidades com estatísticas")
def listar_unidades(request: Request, centro: int | None = None):
    return _agrupar(base(request), "unidade", centro=centro)


@app.get("/unidades/{id_unidade}", tags=["Unidades"], summary="Unidade com o ranking interno")
def obter_unidade(request: Request, id_unidade: int):
    b = base(request)
    u = next((g for g in _agrupar(b, "unidade") if g["id"] == id_unidade), None)
    if u is None:
        raise HTTPException(404, f"Unidade {id_unidade} não encontrada")
    docs = _ordenar([d for d in b.docentes if d["unidade"].get("id") == id_unidade], "score")
    u["docentes"] = [resumo(d) for d in docs]
    return u
