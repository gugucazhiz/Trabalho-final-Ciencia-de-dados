"""API REST do Ranking dos Docentes da UFRN.

Leitura: ranking, decomposição das notas, metodologia, disciplinas lecionadas.
Escrita: só os relatos anônimos de aprovação/reprovação dos estudantes, que NÃO entram no score.
"""
from __future__ import annotations

import logging
import os
import statistics
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from .dados import DIMENSOES, Base, resumo, sem_acento
from .relatos import RESULTADOS, VAZIO, LimiteExcedido, Relatos, dispositivo_valido

log = logging.getLogger("ranking-api")

Ordem = Literal["score", "ensino", "pesquisa", "extensao", "digital", "aprovacao", "nome"]
SITUACOES = {
    "flag_cargo_gestao": "Direção/chefia",
    "flag_licenca_prolongada": "Licença",
    "flag_afastado_capacitacao": "Afastamento p/ capacitação",
    "flag_ingresso_recente": "Ingresso recente",
    "flag_cedido": "Cedido (fora do ranking)",
}
Situacao = Literal[tuple(SITUACOES)]
Estrela = Annotated[int, Field(ge=1, le=5)]
Taxa = Annotated[float, Field(ge=0, le=100)]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.base = Base.carregar()
    try:
        app.state.relatos = Relatos.iniciar()
    except Exception:  # sem banco, o ranking continua no ar; só os relatos ficam indisponíveis
        log.exception("Banco de relatos indisponível")
        app.state.relatos = None
    yield


app = FastAPI(
    title="Ranking dos Docentes da UFRN — API",
    version="1.1.0",
    description=(
        "Ranking público dos docentes da UFRN, calculado a partir dos dados abertos do dados.ufrn.br e das "
        "páginas públicas do SIGAA. As notas são relativas ao departamento de lotação. Metodologia em `/metodologia`.\n\n"
        "**Relatos de aprovação:** estudantes podem relatar, de forma anônima, se foram aprovados ou reprovados numa "
        "disciplina que o docente lecionou. Os relatos **não entram no score**; servem para consulta e filtro. "
        "Para enviar, mande o cabeçalho `X-Dispositivo` com um UUID aleatório gerado e guardado pelo seu app."
    ),
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",")],
    allow_methods=["GET", "PUT", "DELETE"],
    allow_headers=["*"],
)


def base(request: Request) -> Base:
    return request.app.state.base


def relatos_ou_503(request: Request) -> Relatos:
    r = request.app.state.relatos
    if r is None:
        raise HTTPException(503, "Relatos temporariamente indisponíveis (banco de dados fora do ar).")
    return r


def _resumo_relatos(request: Request) -> dict[str, dict]:
    r = request.app.state.relatos
    if r is None:
        return {}
    try:
        return r.resumo_por_docente()
    except Exception:
        log.exception("Falha ao ler resumo de relatos")
        return {}


def _ip(request: Request) -> str:
    # No Render a requisição passa por um proxy: o IP real é o primeiro de X-Forwarded-For
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


def _com_relatos(d: dict, rel: dict[str, dict]) -> dict:
    return {**resumo(d), "relatos": rel.get(d["siape"], VAZIO)}


def _ordenar(lista: list[dict], ordem: str, rel: dict[str, dict]) -> list[dict]:
    """Elegíveis antes; NULL ("não se aplica" / sem relatos) no fim; empate desfeito pelo nome."""
    def chave(d):
        if ordem == "nome":
            return (0, 0, 0, sem_acento(d["nome"]))
        if ordem == "aprovacao":
            r = rel.get(d["siape"], VAZIO)
            v = r["taxa_aprovacao"]
            return (0 if d["elegivel"] else 1, 1 if v is None else 0, -(v or 0), -r["total"], sem_acento(d["nome"]))
        v = d["score"] if ordem == "score" else (d.get("notas") or {}).get(ordem)
        return (0 if d["elegivel"] else 1, 1 if v is None else 0, -(v or 0), 0, sem_acento(d["nome"]))
    return sorted(lista, key=chave)


def _filtrar(b: Base, rel: dict[str, dict], *, q=None, centro=None, unidade=None, estrelas=None, selo=None,
             situacao=None, elegivel=None, disciplina=None, aprovacao_min=None, aprovacao_max=None,
             relatos_min=None) -> list[dict]:
    termo = sem_acento(q.strip()) if q else ""
    est = set(estrelas or [])
    if disciplina is not None:
        comp = b.componentes.get(str(disciplina))
        if comp is None:
            raise HTTPException(404, f"Disciplina {disciplina} não foi lecionada por nenhum docente do ranking")
        da_disciplina = comp["siapes"]
    usa_relatos = aprovacao_min is not None or aprovacao_max is not None or relatos_min is not None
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
        if disciplina is not None and d["siape"] not in da_disciplina:
            continue
        if usa_relatos:
            r = rel.get(d["siape"], VAZIO)
            if r["total"] < max(1, relatos_min or 1):
                continue
            if aprovacao_min is not None and r["taxa_aprovacao"] < aprovacao_min:
                continue
            if aprovacao_max is not None and r["taxa_aprovacao"] > aprovacao_max:
                continue
        saida.append(d)
    return saida


def _estatisticas(lista: list[dict], rel: dict[str, dict]) -> dict:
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
    aprov = sum(rel.get(d["siape"], VAZIO)["aprovados"] for d in lista)
    reprov = sum(rel.get(d["siape"], VAZIO)["reprovados"] for d in lista)
    return {
        "total": len(lista),
        "elegiveis": len(eleg),
        "score_mediana": round(statistics.median(scores), 2) if scores else None,
        "score_media": round(statistics.fmean(scores), 2) if scores else None,
        "pct_4_5_estrelas": round(100 * (dist["4"] + dist["5"]) / len(eleg), 1) if eleg else None,
        "confianca_media": round(statistics.fmean(c for d in eleg if (c := d.get("confianca")) is not None), 3)
        if any(d.get("confianca") is not None for d in eleg) else None,
        "distribuicao_estrelas": dist,
        "media_por_dimensao": medias,
        "relatos": {"aprovados": aprov, "reprovados": reprov, "total": aprov + reprov,
                    "taxa_aprovacao": round(100 * aprov / (aprov + reprov), 1) if aprov + reprov else None,
                    "docentes_com_relatos": sum(1 for d in lista if d["siape"] in rel)},
    }


# ---------------------------------------------------------------- raiz e ciclo
@app.get("/", include_in_schema=False)
def raiz():
    return RedirectResponse("/docs")


@app.get("/health", tags=["Sistema"])
def health(request: Request):
    b = base(request)
    return {"status": "ok", "ciclo": b.metadados["sk_ciclo"], "docentes": len(b.docentes),
            "relatos": "ok" if request.app.state.relatos is not None else "indisponivel"}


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
    estrelas: list[Estrela] | None = Query(None, description="Repita para várias: ?estrelas=4&estrelas=5"),
    selo: str | None = Query(None, description="Código do selo, ex.: TRIPE_UNIVERSITARIO"),
    situacao: Situacao | None = Query(None, description="Flag de situação funcional"),
    elegivel: bool | None = Query(None, description="false lista os cedidos (fora da ordenação)"),
    disciplina: str | None = Query(None, description="id da disciplina (ver /disciplinas): só quem a lecionou"),
    aprovacao_min: Taxa | None = Query(None, description="Taxa de aprovação relatada mínima (0–100)"),
    aprovacao_max: Taxa | None = Query(None, description="Taxa de aprovação relatada máxima (0–100)"),
    relatos_min: int | None = Query(None, ge=1, description="Mínimo de relatos (exclui quem não tem relatos)"),
    ordem: Ordem = Query("score", description="'aprovacao' ordena pela taxa relatada"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    b = base(request)
    rel = _resumo_relatos(request)
    lista = _ordenar(_filtrar(b, rel, q=q, centro=centro, unidade=unidade, estrelas=estrelas, selo=selo,
                              situacao=situacao, elegivel=elegivel, disciplina=disciplina,
                              aprovacao_min=aprovacao_min, aprovacao_max=aprovacao_max, relatos_min=relatos_min),
                     ordem, rel)
    return {
        "total": len(lista),
        "limit": limit,
        "offset": offset,
        "itens": [_com_relatos(d, rel) for d in lista[offset: offset + limit]],
    }


@app.get("/docentes/estatisticas", tags=["Docentes"], summary="Resumo da seleção filtrada")
def estatisticas_docentes(
    request: Request,
    q: str | None = None,
    centro: int | None = None,
    unidade: int | None = None,
    estrelas: list[Estrela] | None = Query(None),
    selo: str | None = None,
    situacao: Situacao | None = None,
    disciplina: str | None = None,
    aprovacao_min: Taxa | None = None,
    aprovacao_max: Taxa | None = None,
    relatos_min: int | None = Query(None, ge=1),
):
    b = base(request)
    rel = _resumo_relatos(request)
    return _estatisticas(_filtrar(b, rel, q=q, centro=centro, unidade=unidade, estrelas=estrelas, selo=selo,
                                  situacao=situacao, disciplina=disciplina, aprovacao_min=aprovacao_min,
                                  aprovacao_max=aprovacao_max, relatos_min=relatos_min), rel)


@app.get("/docentes/{siape}", tags=["Docentes"], summary="Docente com a decomposição completa da nota")
def obter_docente(request: Request, siape: str):
    d = base(request).por_siape.get(siape)
    if d is None:
        raise HTTPException(404, f"SIAPE {siape} não encontrado no ciclo")
    return {**d, "relatos": _resumo_relatos(request).get(siape, VAZIO)}


# ---------------------------------------------------------------- disciplinas e relatos
def _docente_ou_404(b: Base, siape: str) -> dict:
    d = b.por_siape.get(siape)
    if d is None:
        raise HTTPException(404, f"SIAPE {siape} não encontrado no ciclo")
    return d


@app.get("/docentes/{siape}/disciplinas", tags=["Relatos"],
         summary="Disciplinas que o docente lecionou na janela, com os relatos de aprovação de cada uma")
def disciplinas_do_docente(request: Request, siape: str,
                           x_dispositivo: str | None = Header(None, description="UUID do dispositivo (opcional)")):
    b = base(request)
    _docente_ou_404(b, siape)
    r = request.app.state.relatos
    por_disc = r.por_disciplina(siape) if r else {}
    meus = r.meus(siape, x_dispositivo) if r else {}
    aprov = sum(v["aprovados"] for v in por_disc.values())
    reprov = sum(v["reprovados"] for v in por_disc.values())
    return {
        "siape": siape,
        "relatos_disponiveis": r is not None,
        "geral": {"aprovados": aprov, "reprovados": reprov, "total": aprov + reprov,
                  "taxa_aprovacao": round(100 * aprov / (aprov + reprov), 1) if aprov + reprov else None},
        "disciplinas": [{**disc, "relatos": por_disc.get(disc["id"], VAZIO), "meu_relato": meus.get(disc["id"])}
                        for disc in b.disciplinas.get(siape, [])],
    }


class NovoRelato(BaseModel):
    resultado: Literal["APROVADO", "REPROVADO"]


def _validar_envio(b: Base, siape: str, id_componente: str, dispositivo: str | None) -> None:
    _docente_ou_404(b, siape)
    if not any(disc["id"] == id_componente for disc in b.disciplinas.get(siape, [])):
        raise HTTPException(404, "Essa disciplina não aparece entre as que o docente lecionou na janela")
    if not dispositivo_valido(dispositivo):
        raise HTTPException(400, "Envie o cabeçalho X-Dispositivo com um UUID gerado pelo app")


@app.put("/docentes/{siape}/disciplinas/{id_componente}/relato", tags=["Relatos"],
         summary="Relatar aprovação ou reprovação (um por dispositivo; enviar de novo troca o anterior)")
def enviar_relato(request: Request, siape: str, id_componente: str, corpo: NovoRelato,
                  x_dispositivo: str | None = Header(None, description="UUID aleatório do dispositivo")):
    b = base(request)
    _validar_envio(b, siape, id_componente, x_dispositivo)
    r = relatos_ou_503(request)
    assert corpo.resultado in RESULTADOS
    try:
        r.registrar(siape, id_componente, corpo.resultado, x_dispositivo, _ip(request))
    except LimiteExcedido:
        raise HTTPException(429, "Muitos relatos em pouco tempo. Tente de novo em uma hora.")
    return disciplinas_do_docente(request, siape, x_dispositivo)


@app.delete("/docentes/{siape}/disciplinas/{id_componente}/relato", tags=["Relatos"],
            summary="Apagar o próprio relato")
def apagar_relato(request: Request, siape: str, id_componente: str,
                  x_dispositivo: str | None = Header(None, description="UUID do dispositivo que enviou")):
    b = base(request)
    _validar_envio(b, siape, id_componente, x_dispositivo)
    if not relatos_ou_503(request).remover(siape, id_componente, x_dispositivo):
        raise HTTPException(404, "Não há relato deste dispositivo para essa disciplina")
    return disciplinas_do_docente(request, siape, x_dispositivo)


@app.get("/relatos/resumo", tags=["Relatos"], summary="Taxa de aprovação relatada de cada docente com relatos")
def resumo_relatos(request: Request):
    relatos_ou_503(request)
    return {"por_docente": _resumo_relatos(request)}


@app.get("/disciplinas", tags=["Relatos"], summary="Busca disciplinas lecionadas por docentes do ranking")
def buscar_disciplinas(request: Request, q: str = Query(..., min_length=2, description="Código ou parte do nome"),
                       limit: int = Query(20, ge=1, le=100)):
    termo = sem_acento(q.strip())
    achados = [c for c in base(request).componentes.values() if termo in c["_busca"]]
    achados.sort(key=lambda c: (not c["_busca"].startswith(termo), -len(c["siapes"]), c["nome"]))
    return [{"id": c["id"], "codigo": c["codigo"], "nome": c["nome"], "docentes": len(c["siapes"])}
            for c in achados[:limit]]


@app.get("/disciplinas/{id_componente}", tags=["Relatos"], summary="Disciplina e os docentes que a lecionaram")
def obter_disciplina(request: Request, id_componente: str):
    c = base(request).componentes.get(id_componente)
    if c is None:
        raise HTTPException(404, "Disciplina não encontrada")
    return {"id": c["id"], "codigo": c["codigo"], "nome": c["nome"], "siapes": sorted(c["siapes"])}


# ---------------------------------------------------------------- unidades
def _agrupar(b: Base, rel: dict[str, dict], campo: str, centro: int | None = None) -> list[dict]:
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
        g["estatisticas"] = _estatisticas(docs, rel)
        saida.append(g)
    return sorted(saida, key=lambda g: sem_acento(g["sigla"] or g["nome"]))


@app.get("/centros", tags=["Unidades"], summary="Centros com estatísticas")
def listar_centros(request: Request):
    return _agrupar(base(request), _resumo_relatos(request), "centro")


@app.get("/centros/{id_centro}", tags=["Unidades"], summary="Centro com seus departamentos")
def obter_centro(request: Request, id_centro: int):
    b, rel = base(request), _resumo_relatos(request)
    c = next((g for g in _agrupar(b, rel, "centro") if g["id"] == id_centro), None)
    if c is None:
        raise HTTPException(404, f"Centro {id_centro} não encontrado")
    c["unidades"] = _agrupar(b, rel, "unidade", centro=id_centro)
    return c


@app.get("/unidades", tags=["Unidades"], summary="Departamentos/unidades com estatísticas")
def listar_unidades(request: Request, centro: int | None = None):
    return _agrupar(base(request), _resumo_relatos(request), "unidade", centro=centro)


@app.get("/unidades/{id_unidade}", tags=["Unidades"], summary="Unidade com o ranking interno")
def obter_unidade(request: Request, id_unidade: int):
    b, rel = base(request), _resumo_relatos(request)
    u = next((g for g in _agrupar(b, rel, "unidade") if g["id"] == id_unidade), None)
    if u is None:
        raise HTTPException(404, f"Unidade {id_unidade} não encontrada")
    docs = _ordenar([d for d in b.docentes if d["unidade"].get("id") == id_unidade], "score", rel)
    u["docentes"] = [_com_relatos(d, rel) for d in docs]
    return u
