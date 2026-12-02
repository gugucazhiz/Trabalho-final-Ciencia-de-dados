"""Verificação de vínculos pendentes nas páginas públicas do SIGAA.

Para cada linha da planilha de revisão e cada candidato, abre a aba pública do
docente no SIGAA e conta quantos dos registros pendentes aparecem lá:
  - Extensão              -> extensao.jsf    : títulos das ações
  - Iniciação Científica  -> pesquisa.jsf    : códigos dos projetos dos bolsistas
  - Avaliações            -> disciplinas.jsf : (semestre, código da disciplina) das turmas

Resultado por candidato: CONFIRMADO (>= 80% encontrados e nome parecido),
CONTRADITO (nada encontrado) ou INCONCLUSIVO. Pendência com exatamente um
candidato CONFIRMADO vira vínculo automático (método CONFIRMADO_SIGAA).

Uso:  python -m ranking_etl.verificacao [--ciclo DIR] [--intervalo 1.0]
Gera curadoria/evidencias_sigaa.csv (todas as checagens) e
curadoria/vinculos_sigaa.csv (vínculos confirmados). Rode o pipeline depois.
"""
from __future__ import annotations

import argparse
import difflib
import html
import re
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

from .fontes import USER_AGENT  # também força IPv4 (o AAAA do SIGAA não responde)
from .limpeza import ler_csv, ler_varios, normalizar_nome, normalizar_texto, para_data

URL_ABA = "https://sigaa.ufrn.br/sigaa/public/docente/{aba}.jsf?siape={siape}"
ABA_POR_TIPO = {"ACAO_EXTENSAO": "extensao", "ID_SERVIDOR": "pesquisa", "ID_DOCENTE_SIGAA": "disciplinas"}
LIMIAR_CONFIRMA = 0.8
SIM_MINIMA = {"ACAO_EXTENSAO": 0.6, "ID_SERVIDOR": 0.6, "ID_DOCENTE_SIGAA": 0.75}
_PERIODO = re.compile(r"\b(20\d\d\.[1-4])\b")


# ---------------------------------------------------------------------------
# Regras puras (testáveis sem rede)
# ---------------------------------------------------------------------------
def texto_pagina(bruto_html: str) -> str:
    sem_script = re.sub(r"<script.*?</script>|<style.*?</style>", " ", bruto_html, flags=re.S)
    return normalizar_texto(html.unescape(re.sub(r"<[^>]+>", " ", sem_script))) or ""


def segmentos_por_periodo(texto: str) -> dict[str, str]:
    """Divide a página de disciplinas em blocos por semestre ('2024.1' -> trecho)."""
    marcas = list(_PERIODO.finditer(texto))
    blocos: dict[str, str] = {}
    for i, m in enumerate(marcas):
        fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        blocos[m.group(1)] = blocos.get(m.group(1), "") + " " + texto[m.end():fim]
    return blocos


def contar_encontrados(tipo: str, registros: list, texto: str) -> int:
    if tipo == "ID_DOCENTE_SIGAA":
        blocos = segmentos_por_periodo(texto)
        return sum(1 for periodo, codigo in registros if codigo and codigo in blocos.get(periodo, ""))
    return sum(1 for r in registros if r and r in texto)


def classificar(tipo: str, encontrados: int, total: int, similaridade: float) -> str:
    if total == 0:
        return "INCONCLUSIVO"
    if encontrados == 0:
        return "CONTRADITO"
    if encontrados / total >= LIMIAR_CONFIRMA and similaridade >= SIM_MINIMA[tipo]:
        return "CONFIRMADO"
    return "INCONCLUSIVO"


def decidir_vinculos(evid: pd.DataFrame) -> pd.DataFrame:
    """Só vincula quando exatamente um candidato da linha foi CONFIRMADO."""
    conf = evid[evid["resultado"] == "CONFIRMADO"]
    unicos = conf.groupby(["tipo_identificador", "valores"]).filter(lambda g: g["siape"].nunique() == 1)
    linhas = []
    for r in unicos.drop_duplicates(["tipo_identificador", "valores"]).itertuples():
        for v in str(r.valores).split(","):
            linhas.append(dict(tipo_identificador=r.tipo_identificador, valor=v.strip(), siape=r.siape,
                               evidencia=r.evidencia, data=r.data))
    return pd.DataFrame(linhas, columns=["tipo_identificador", "valor", "siape", "evidencia", "data"])


# ---------------------------------------------------------------------------
# Coleta com cache
# ---------------------------------------------------------------------------
class Paginas:
    def __init__(self, cache: Path, intervalo: float = 1.0, validade_dias: int = 30, log=print):
        self.cache, self.intervalo, self.validade, self.log = Path(cache), intervalo, validade_dias, log
        self.baixadas = 0

    def texto(self, aba: str, siape: str) -> str | None:
        arq = self.cache / aba / f"{siape}.txt"
        if arq.exists() and (time.time() - arq.stat().st_mtime) < self.validade * 86400:
            return arq.read_text(encoding="utf-8")
        try:
            req = urllib.request.Request(URL_ABA.format(aba=aba, siape=siape), headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                txt = texto_pagina(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 - registra e segue
            self.log(f"  falha {aba}/{siape}: {str(e)[:80]}")
            return None
        finally:
            time.sleep(self.intervalo)
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(txt, encoding="utf-8")
        self.baixadas += 1
        if self.baixadas % 100 == 0:
            self.log(f"  {self.baixadas} páginas do SIGAA consultadas")
        return txt


# ---------------------------------------------------------------------------
# Registros pendentes de cada linha
# ---------------------------------------------------------------------------
class Registros:
    def __init__(self, raiz_raw: Path, periodos: list[str], ini: pd.Timestamp, fim: pd.Timestamp):
        r = Path(raiz_raw)
        atv = ler_varios(sorted((r / "atividades-de-extensao").glob("*.csv")))
        self.titulos = dict(zip(atv["id_atividade"], atv["titulo"].map(lambda t: (normalizar_texto(t) or "")[:60])))
        bo = ler_varios(sorted((r / "bolsistas-de-iniciacao-cientifica").glob("*.csv")))
        bo["ini"] = para_data(bo["inicio"])
        na_janela = bo[(bo["ini"] >= ini) & (bo["ini"] <= fim)]
        self.codigos_ic = na_janela.groupby("id_orientador")["codigo_projeto"].agg(lambda s: sorted(set(s.dropna())))
        self.codigos_ic_todos = bo.groupby("id_orientador")["codigo_projeto"].agg(lambda s: sorted(set(s.dropna())))
        comp = ler_varios(sorted((r / "componentes-curriculares").glob("*.csv")), usecols=["id_componente", "codigo"])
        codigo = dict(zip(comp["id_componente"], comp["codigo"].map(normalizar_texto)))
        tu = ler_varios(sorted((r / "turmas").glob("*.csv")), usecols=["id_turma", "id_componente_curricular"])
        comp_turma = dict(zip(tu["id_turma"], tu["id_componente_curricular"]))
        av = ler_varios(sorted((r / "avaliacoes-de-docencia").glob("*.csv")),
                        usecols=["id_docente", "id_turma", "ano", "periodo"])
        av["per"] = av["ano"] + "." + av["periodo"]
        av = av[av["per"].isin(periodos)]
        av["codigo"] = av["id_turma"].map(comp_turma).map(codigo)
        self.turmas_doc = av.dropna(subset=["codigo"]).groupby("id_docente").apply(
            lambda g: sorted(set(zip(g["per"], g["codigo"]))), include_groups=False)

    def de(self, tipo: str, valores: str) -> list:
        ids = [v.strip() for v in str(valores).split(",") if v.strip()]
        if tipo == "ACAO_EXTENSAO":
            return [self.titulos[i] for i in ids if self.titulos.get(i)]
        if tipo == "ID_SERVIDOR":
            return list(self.codigos_ic.get(ids[0], [])) or list(self.codigos_ic_todos.get(ids[0], []))
        if tipo == "ID_DOCENTE_SIGAA":
            return list(self.turmas_doc.get(ids[0], []))
        return []


def _descrever(tipo: str, enc: int, tot: int) -> str:
    o_que = {"ACAO_EXTENSAO": "ações de extensão", "ID_SERVIDOR": "projetos de IC",
             "ID_DOCENTE_SIGAA": "turmas avaliadas"}[tipo]
    return f"{enc} de {tot} {o_que} na página pública do docente no SIGAA"


def verificar(revisao: Path, raiz_raw: Path, periodos: list[str], ini: pd.Timestamp, fim: pd.Timestamp,
              nomes: dict[str, str], paginas: Paginas, log=print) -> pd.DataFrame:
    rev = pd.read_excel(revisao, sheet_name="Revisao", dtype=str)
    regs = Registros(raiz_raw, periodos, ini, fim)
    hoje = date.today().isoformat()
    linhas = []
    for i, r in enumerate(rev.itertuples(index=False), 1):
        tipo, valores, nome = r[17], r[18], r[5]
        registros = regs.de(tipo, valores)
        for k, siape in enumerate([r[19], r[20], r[21]], 1):
            if not isinstance(siape, str) or not siape.strip():
                continue
            sim = difflib.SequenceMatcher(None, normalizar_nome(nome) or "", nomes.get(siape, "")).ratio()
            if not registros:
                enc, tot, res = 0, 0, "INCONCLUSIVO"
            else:
                txt = paginas.texto(ABA_POR_TIPO[tipo], siape)
                if txt is None:
                    enc, tot, res = 0, len(registros), "INCONCLUSIVO"
                else:
                    enc, tot = contar_encontrados(tipo, registros, txt), len(registros)
                    res = classificar(tipo, enc, tot, sim)
            linhas.append(dict(tipo_identificador=tipo, valores=valores, candidato=k, siape=siape,
                               similaridade=round(sim, 3), encontrados=enc, total=tot, resultado=res,
                               evidencia=_descrever(tipo, enc, tot) if tot else "sem registros para conferir",
                               data=hoje))
        if i % 50 == 0:
            log(f"  {i}/{len(rev)} linhas verificadas")
    return pd.DataFrame(linhas)


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    raiz = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ciclo", type=Path, help="pasta do ciclo (padrão: mais recente de data/curated/real)")
    ap.add_argument("--intervalo", type=float, default=1.0, help="segundos entre requisições ao SIGAA")
    ap.add_argument("--planilha", type=Path, help="planilha de revisão (padrão: a mais recente do ciclo)")
    a = ap.parse_args(argv)
    ciclo = a.ciclo or sorted((raiz / "data" / "curated" / "real").glob("ciclo_*"))[-1]
    tab = ciclo / "tabelas"
    per = pd.read_csv(tab / "dw.dim_periodo_letivo.csv", dtype=str)
    periodos = per["ano_periodo"].tolist()
    ini = pd.Timestamp(int(periodos[0][:4]), 1, 1)
    fim = pd.Timestamp(int(periodos[-1][:4]), 12, 31)
    doc = ler_csv(raiz / "data" / "raw" / "real" / "docentes" / "docentes.csv")
    nomes = dict(zip(doc["siape"], doc["nome"].map(normalizar_nome)))
    cur = raiz / "etl" / "curadoria"
    pag = Paginas(raiz / "data" / "raw" / "real" / "sigaa_paginas", a.intervalo)
    from .curadoria import planilha_mais_recente
    planilha = a.planilha or planilha_mais_recente(ciclo)
    print(f"Verificando {planilha} no SIGAA ...", flush=True)
    evid = verificar(planilha, raiz / "data" / "raw" / "real", periodos, ini, fim,
                     nomes, pag, log=lambda m: print(m, flush=True))
    cur.mkdir(parents=True, exist_ok=True)
    evid.to_csv(cur / "evidencias_sigaa.csv", sep=";", index=False, encoding="utf-8")
    vinc = decidir_vinculos(evid)
    anterior = cur / "vinculos_sigaa.csv"
    if anterior.exists() and anterior.stat().st_size:
        velho = pd.read_csv(anterior, sep=";", dtype=str)
        velho = velho[~velho.set_index(["tipo_identificador", "valor"]).index.isin(
            vinc.set_index(["tipo_identificador", "valor"]).index)]
        vinc = pd.concat([velho, vinc], ignore_index=True)
    vinc.to_csv(anterior, sep=";", index=False, encoding="utf-8")
    resumo = evid.groupby(["tipo_identificador", "resultado"]).size().unstack(fill_value=0)
    print(resumo.to_string())
    print(f"{len(vinc)} vínculos confirmados pelo SIGAA em {anterior}. Rode o pipeline para aplicá-los.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
