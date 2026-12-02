"""Resolução de identidade: siape (canônico) x id_servidor x id_docente x nome.

Implementa a cascata documentada em docs/01-modelagem-dimensional.md §3:
  1 DIRETO | 2a PONTE_TURMA | 2b PONTE_PROJ_ENSINO | 3 NOME_UNIDADE |
  4 NOME_GLOBAL | 5 FUZZY (só gera pendência) | MANUAL (curadoria)
Princípio: atribuir produção à pessoa errada é pior do que não atribuir.
"""
from __future__ import annotations

import difflib
import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .limpeza import chave_blocking, normalizar_nome

CONF = {
    "DIRETO": 1.0, "MANUAL": 1.0, "CONFIRMADO_SIGAA": 0.98, "PONTE_TURMA": 0.99, "PONTE_TURMA_UNICO": 0.90,
    "PONTE_PROJ_ENSINO": 0.99, "NOME_UNIDADE": 0.95, "NOME_GLOBAL": 0.85, "FUZZY": 0.70,
}
LIMIAR_FUZZY = 0.92
TIPOS_XREF = {"SIAPE", "ID_SERVIDOR", "ID_DOCENTE_SIGAA", "ID_LATTES", "GITHUB", "YOUTUBE", "SITE"}


@dataclass
class Registro:
    """Acumula o crosswalk e as pendências ao longo do pipeline."""
    xref: list[dict] = field(default_factory=list)
    pendentes: list[dict] = field(default_factory=list)

    def vincular(self, tipo, valor, siape, metodo, evid=1, conflitos=0, dataset=""):
        self.xref.append(dict(tipo_identificador=tipo, valor=str(valor), siape=str(siape),
                              metodo_vinculo=metodo, confianca=CONF[metodo],
                              qtd_evidencias=int(evid), qtd_conflitos=int(conflitos),
                              dataset_origem=dataset))

    def pendente(self, dataset, chave, motivo, nome=None, id_inf=None, unidade=None,
                 candidatos=None):
        self.pendentes.append(dict(
            dataset_origem=dataset, chave_registro=str(chave), nome_informado=nome,
            id_informado=None if id_inf is None else str(id_inf),
            id_unidade_informada=None if unidade is None or pd.isna(unidade) else int(unidade),
            motivo=motivo,
            candidatos=json.dumps(candidatos, ensure_ascii=False) if candidatos else None,
            status_revisao="ABERTO"))

    def mapa(self, tipo: str) -> dict[str, tuple[str, str, float]]:
        """valor -> (siape, metodo, confianca) para um tipo de identificador."""
        return {x["valor"]: (x["siape"], x["metodo_vinculo"], x["confianca"])
                for x in self.xref if x["tipo_identificador"] == tipo}


# ---------------------------------------------------------------------------
# Cadastro mestre
# ---------------------------------------------------------------------------
@dataclass
class Cadastro:
    mestre: pd.DataFrame                 # siape, nome, nome_normalizado, lotacao, centro...
    nome_por_siape: dict[str, str]       # docentes ∪ servidores (inclui aposentados/TAEs)
    siapes_por_nome: dict[str, set]      # idem, para detectar homônimos em toda a UFRN
    centro_de_unidade: dict[int, int]

    def __post_init__(self):
        m = self.mestre
        self._por_nome = defaultdict(list)
        for s, n in zip(m["siape"], m["nome_normalizado"]):
            self._por_nome[n].append(s)
        self._bloco = defaultdict(list)
        for s, n in zip(m["siape"], m["nome_normalizado"]):
            self._bloco[chave_blocking(n)].append((s, n))
        self._lotacao = dict(zip(m["siape"], m["id_unidade_lotacao"]))

    def candidatos(self, nome_norm: str) -> list[str]:
        return self._por_nome.get(nome_norm, [])

    def mesma_area(self, siape: str, id_unidade) -> bool:
        """Mesma unidade de lotação ou mesmo centro."""
        if id_unidade is None or pd.isna(id_unidade):
            return False
        lot = self._lotacao.get(siape)
        if lot is None:
            return False
        uid = int(id_unidade)
        if lot == uid:
            return True
        c1, c2 = self.centro_de_unidade.get(lot), self.centro_de_unidade.get(uid)
        return c1 is not None and c1 == c2

    def fuzzy(self, nome_norm: str, id_unidade) -> list[dict]:
        saida = []
        for s, n in self._bloco.get(chave_blocking(nome_norm), []):
            r = difflib.SequenceMatcher(None, nome_norm, n).ratio()
            if r >= LIMIAR_FUZZY and (pd.isna(id_unidade) or self.mesma_area(s, id_unidade)):
                saida.append({"siape": s, "nome": n, "similaridade": round(r, 3)})
        return sorted(saida, key=lambda x: -x["similaridade"])[:5]


def contar_por_chave(df: pd.DataFrame, chave: str, valor: str = "siape") -> dict[str, dict[str, int]]:
    """{chave: {valor: ocorrências}} sem groupby.agg retornando dict (instável no pandas 3)."""
    saida: dict[str, dict[str, int]] = defaultdict(dict)
    for (k, v), n in df.groupby([chave, valor]).size().items():
        saida[k][v] = int(n)
    return dict(saida)


def construir_cadastro(docentes: pd.DataFrame, pessoas: pd.DataFrame,
                       dim_unidade: pd.DataFrame) -> Cadastro:
    m = docentes.copy()
    m["nome_normalizado"] = m["nome"].map(normalizar_nome)
    m["id_unidade_lotacao"] = pd.to_numeric(m["id_unidade_lotacao"], errors="coerce").astype("Int64")
    m = m.drop_duplicates("siape").sort_values("siape", key=lambda s: s.astype(int))
    m = m.reset_index(drop=True)
    m["id_docente_mestre"] = np.arange(1, len(m) + 1)

    nome_por_siape: dict[str, str] = {}
    for df in (pessoas, docentes):  # docentes por último: prevalece
        nome_por_siape.update(zip(df["siape"].astype(str), df["nome"].map(normalizar_nome)))
    siapes_por_nome: dict[str, set] = defaultdict(set)
    for s, n in nome_por_siape.items():
        if isinstance(n, str):
            siapes_por_nome[n].add(s)

    m["flag_homonimo"] = m["nome_normalizado"].map(lambda n: len(siapes_por_nome.get(n, ())) > 1)
    m["chave_fonetica"] = m["nome_normalizado"].map(chave_blocking)
    m["origem_cadastro"] = "DOCENTES"
    centro = {int(u): int(c) for u, c in zip(dim_unidade["id_unidade"], dim_unidade["id_centro"])
              if pd.notna(c)}
    return Cadastro(m, nome_por_siape, dict(siapes_por_nome), centro)


# ---------------------------------------------------------------------------
# Nível 0: curadoria manual
# ---------------------------------------------------------------------------
def aplicar_manuais(reg: Registro, caminho: Path | None) -> set[tuple[str, str]]:
    """CSV tipo_identificador;valor;siape;justificativa. Tem precedência sobre tudo."""
    if not caminho or not Path(caminho).exists():
        return set()
    df = pd.read_csv(caminho, sep=";", dtype=str).dropna(subset=["tipo_identificador", "valor", "siape"])
    for r in df.itertuples():
        reg.vincular(r.tipo_identificador, r.valor, r.siape, "MANUAL", dataset="curadoria")
    return set(zip(df["tipo_identificador"], df["valor"]))


def aplicar_confirmados_sigaa(reg: Registro, caminho: Path | None) -> set[tuple[str, str]]:
    """CSV gerado por `python -m ranking_etl.verificacao`: vínculos cuja produção pendente
    aparece na página pública do candidato no SIGAA. Aplicar ANTES dos manuais
    (a decisão humana, registrada depois, prevalece)."""
    if not caminho or not Path(caminho).exists() or not Path(caminho).stat().st_size:
        return set()
    df = pd.read_csv(caminho, sep=";", dtype=str).dropna(subset=["tipo_identificador", "valor", "siape"])
    for r in df.itertuples():
        reg.vincular(r.tipo_identificador, r.valor, r.siape, "CONFIRMADO_SIGAA", dataset="sigaa:" + str(r.evidencia))
    return set(zip(df["tipo_identificador"], df["valor"]))


# ---------------------------------------------------------------------------
# Nível 2a: id_docente (SIGAA) -> siape via id_turma
# ---------------------------------------------------------------------------
def resolver_id_docente(reg: Registro, avaliacoes: pd.DataFrame, turmas: pd.DataFrame,
                        cad: Cadastro, ja_resolvidos: set = frozenset()) -> None:
    av = avaliacoes[["id_docente", "nome_docente", "id_turma"]].dropna(subset=["id_docente", "id_turma"])
    av = av.drop_duplicates()
    tu = turmas[["id_turma", "siape"]].dropna().drop_duplicates()
    j = av.merge(tu, on="id_turma", how="inner")
    j["nome_av"] = j["nome_docente"].map(normalizar_nome)
    j["nome_ok"] = j["nome_av"] == j["siape"].map(cad.nome_por_siape)

    confirmados = contar_por_chave(j[j["nome_ok"]], "id_docente")
    docentes_por_turma = tu.groupby("id_turma")["siape"].nunique()
    unicos = j[j["id_turma"].map(docentes_por_turma) == 1]
    unicos = contar_por_chave(unicos, "id_docente")
    nomes = av.groupby("id_docente")["nome_docente"].first()
    siapes_universo = set(cad.mestre["siape"])

    for id_doc in av["id_docente"].unique():
        if ("ID_DOCENTE_SIGAA", str(id_doc)) in ja_resolvidos:
            continue
        conf = confirmados.get(id_doc)
        if conf:
            if len(conf) > 1:
                reg.pendente("avaliacoes-de-docencia", id_doc, "CONFLITO_PONTE",
                             nome=nomes.get(id_doc), id_inf=id_doc,
                             candidatos=[{"siape": s, "turmas": n} for s, n in conf.items()])
                continue
            siape, evid = next(iter(conf.items()))
            metodo = "PONTE_TURMA"
        else:
            uni = unicos.get(id_doc)
            if uni and len(uni) == 1 and next(iter(uni.values())) >= 2:
                siape, evid = next(iter(uni.items()))
                metodo = "PONTE_TURMA_UNICO"  # nome mudou? turma só tinha ele, >= 2 vezes
            else:
                reg.pendente("avaliacoes-de-docencia", id_doc, "SEM_CANDIDATO",
                             nome=nomes.get(id_doc), id_inf=id_doc)
                continue
        if siape not in siapes_universo:
            reg.pendente("avaliacoes-de-docencia", id_doc, "FORA_DO_UNIVERSO",
                         nome=nomes.get(id_doc), id_inf=id_doc, candidatos=[{"siape": siape}])
            continue
        reg.vincular("ID_DOCENTE_SIGAA", id_doc, siape, metodo, evid=evid,
                     dataset="avaliacoes-de-docencia x turmas")


# ---------------------------------------------------------------------------
# Níveis 3-5: casamento por nome
# ---------------------------------------------------------------------------
def casar_por_nome(cad: Cadastro, nome: str, id_unidade=None) -> dict:
    """Retorna {siape, metodo} ou {motivo, candidatos} para um nome informado."""
    n = normalizar_nome(nome)
    if not isinstance(n, str):
        return {"motivo": "SEM_CANDIDATO"}
    cands = cad.candidatos(n)
    na_ufrn = cad.siapes_por_nome.get(n, set())
    if not cands:
        if na_ufrn:  # é servidor, mas não docente do universo (TAE, aposentado...)
            return {"motivo": "FORA_DO_UNIVERSO", "candidatos": [{"siape": s} for s in sorted(na_ufrn)]}
        fz = cad.fuzzy(n, id_unidade)
        if fz:
            return {"motivo": "FUZZY_BAIXA_CONFIANCA", "candidatos": fz}
        return {"motivo": "SEM_CANDIDATO"}
    na_area = [s for s in cands if cad.mesma_area(s, id_unidade)]
    if len(na_area) == 1:
        return {"siape": na_area[0], "metodo": "NOME_UNIDADE"}
    if len(cands) == 1 and len(na_ufrn) <= 1:
        return {"siape": cands[0], "metodo": "NOME_GLOBAL"}
    motivo = "HOMONIMO" if len(na_ufrn) > 1 else "MULTIPLOS_CANDIDATOS"
    return {"motivo": motivo, "candidatos": [{"siape": s} for s in sorted(na_ufrn | set(cands))]}


# ---------------------------------------------------------------------------
# Nível 2b + nome: id_servidor -> siape
# ---------------------------------------------------------------------------
def resolver_id_servidor(reg: Registro, projetos_ensino: pd.DataFrame,
                         observacoes: pd.DataFrame, cad: Cadastro,
                         ja_resolvidos: set = frozenset()) -> None:
    """observacoes: id_servidor, nome, id_unidade, dataset (pesquisadores, IC, grupos)."""
    siapes_universo = set(cad.mestre["siape"])
    ponte = projetos_ensino[["siape", "id_coordenador"]].dropna().astype(str)
    ponte = contar_por_chave(ponte, "id_coordenador")
    resolvidos = set()
    for id_serv, contagem in ponte.items():
        if ("ID_SERVIDOR", id_serv) in ja_resolvidos:
            resolvidos.add(id_serv)
            continue
        if len(contagem) > 1:
            reg.pendente("projetos-de-ensino", id_serv, "CONFLITO_PONTE", id_inf=id_serv,
                         candidatos=[{"siape": s, "ocorrencias": n} for s, n in contagem.items()])
            resolvidos.add(id_serv)
            continue
        siape, evid = next(iter(contagem.items()))
        if siape in siapes_universo:
            reg.vincular("ID_SERVIDOR", id_serv, siape, "PONTE_PROJ_ENSINO", evid=evid,
                         dataset="projetos-de-ensino")
        resolvidos.add(id_serv)

    obs = observacoes.dropna(subset=["id_servidor"]).copy()
    obs["id_servidor"] = obs["id_servidor"].astype(str)
    obs = obs[~obs["id_servidor"].isin(resolvidos)]
    obs = obs[~obs["id_servidor"].map(lambda v: ("ID_SERVIDOR", v) in ja_resolvidos)]
    for id_serv, grupo in obs.groupby("id_servidor"):
        achados: dict[str, str] = {}
        ultima = None
        for r in grupo.drop_duplicates(["nome", "id_unidade"]).itertuples():
            res = casar_por_nome(cad, r.nome, r.id_unidade)
            ultima = (r, res)
            if "siape" in res:
                # o método mais forte observado vence
                atual = achados.get(res["siape"])
                if atual is None or CONF[res["metodo"]] > CONF[atual]:
                    achados[res["siape"]] = res["metodo"]
        if len(achados) == 1:
            siape, metodo = next(iter(achados.items()))
            reg.vincular("ID_SERVIDOR", id_serv, siape, metodo, evid=len(grupo),
                         dataset="+".join(sorted(grupo["dataset"].unique())))
        elif len(achados) > 1:
            reg.pendente("id_servidor", id_serv, "CONFLITO_PONTE", id_inf=id_serv,
                         candidatos=[{"siape": s, "metodo": m} for s, m in achados.items()])
        elif ultima is not None:
            r, res = ultima
            reg.pendente(r.dataset, id_serv, res["motivo"], nome=r.nome, id_inf=id_serv,
                         unidade=r.id_unidade, candidatos=res.get("candidatos"))


def tabela_xref(reg: Registro, cad: Cadastro) -> pd.DataFrame:
    """Consolida o crosswalk (MANUAL vence; depois maior confiança) no formato do DDL."""
    x = pd.DataFrame(reg.xref)
    if x.empty:
        return x
    x["_ordem"] = (x["metodo_vinculo"] != "MANUAL").astype(int)  # decisão humana sempre vence
    x = x.sort_values(["_ordem", "confianca"], ascending=[True, False])
    x = x.drop_duplicates(["tipo_identificador", "valor"]).drop(columns="_ordem")
    # ACAO_EXTENSAO (curadoria por ação) não é identificador de pessoa: fica fora do crosswalk
    x = x[x["tipo_identificador"].isin(TIPOS_XREF)]
    id_mestre = dict(zip(cad.mestre["siape"], cad.mestre["id_docente_mestre"]))
    x = x[x["siape"].isin(id_mestre)]
    x.insert(0, "id_docente_mestre", x["siape"].map(id_mestre))
    # o DDL guarda PONTE_TURMA_UNICO como PONTE_TURMA (a confiança diferencia)
    x["metodo_vinculo"] = x["metodo_vinculo"].replace({"PONTE_TURMA_UNICO": "PONTE_TURMA"})
    return x.reset_index(drop=True)
