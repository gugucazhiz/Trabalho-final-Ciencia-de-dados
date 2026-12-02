"""Extração: baixa os CSVs do dados.ufrn.br (API CKAN) com cache e manifesto.

Cada arquivo baixado tem o sha256 registrado em manifesto.json; esse manifesto
vai para dw.dim_ciclo_apuracao.hash_insumos, o que torna o ciclo reproduzível.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import socket

_getaddrinfo_original = socket.getaddrinfo


def _getaddrinfo_ipv4_primeiro(*args, **kwargs):
    """sigaa.ufrn.br publica um AAAA que não responde em várias redes: cada conexão
    esperava ~21 s pelo timeout do IPv6 antes de cair no IPv4. Preferimos IPv4."""
    res = _getaddrinfo_original(*args, **kwargs)
    v4 = [r for r in res if r[0] == socket.AF_INET]
    return v4 or res


socket.getaddrinfo = _getaddrinfo_ipv4_primeiro

CKAN = "https://dados.ufrn.br/api/3/action/package_show?id={}"
USER_AGENT = "ranking-docentes-ufrn-etl/1.0 (dados abertos; uso academico)"

# nome lógico -> (dataset CKAN, regex do nome do recurso; None = todos os CSVs)
CATALOGO = {
    "docentes": ("docentes", r"^Docentes$"),
    "pessoas": ("pessoas", r"^Servidores$"),
    "unidades": ("unidades", None),
    "unidades_academicas": ("unidades-academicas", None),
    "avaliacoes": ("avaliacoes-de-docencia", None),
    "pesquisadores": ("pesquisadores", None),
    "bolsistas": ("bolsistas-de-iniciacao-cientifica", None),
    "grupos": ("grupos-de-pesquisa", None),
    "projetos_ensino": ("projetos-de-ensino", None),
    "extensao": ("atividades-de-extensao", None),
    "ausencias": ("ausencias", None),
    "funcoes": ("funcoes", None),
    "componentes": ("componentes-curriculares", None),  # só a verificação no SIGAA usa
}
POR_PERIODO = {
    "turmas": ("turmas", r"Turmas de (\d{4})\.(\d)"),
    "matriculas": ("matriculas-componentes", r"Matr\S*culas de (\d{4})\.(\d)"),
}


@dataclass
class Insumos:
    """Caminhos locais dos CSVs, por nome lógico. Períodos no formato 20251."""
    arquivos: dict[str, list[Path]] = field(default_factory=dict)
    turmas: dict[int, Path] = field(default_factory=dict)
    matriculas: dict[int, Path] = field(default_factory=dict)
    manifesto: dict[str, str] = field(default_factory=dict)  # arquivo -> sha256
    fonte: str = "real"

    def um(self, nome: str) -> Path:
        return self.arquivos[nome][0]


def sha256(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read())


def _baixar(url: str, destino: Path, tentativas: int = 3) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".part")
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, length=1 << 20)
            tmp.replace(destino)
            return
        except Exception:  # noqa: BLE001 - rede instável: tenta de novo
            if i == tentativas - 1:
                raise
            time.sleep(5 * (i + 1))


def _recursos_csv(dataset: str) -> list[dict]:
    res = _get_json(CKAN.format(dataset))["result"]["resources"]
    return [r for r in res if r["url"].lower().endswith(".csv")]


def periodo_int(ano: int, periodo: int) -> int:
    return ano * 10 + periodo


def janela_periodos(periodo_final: int, anos: int) -> list[int]:
    """Os 2*anos semestres regulares terminando em periodo_final (inclusive)."""
    ano, per = divmod(periodo_final, 10)
    saida = []
    for _ in range(anos * 2):
        saida.append(periodo_int(ano, per))
        ano, per = (ano, 1) if per == 2 else (ano - 1, 2)
    return sorted(saida)


def baixar_insumos(raiz: Path, anos_janela: int, periodo_final: int | None = None,
                   atualizar: bool = False, log=print) -> tuple[Insumos, list[int]]:
    """Baixa (ou reaproveita do cache) tudo que o pipeline precisa."""
    raiz = Path(raiz)
    ins = Insumos(fonte="real")

    def obter(dataset: str, recurso: dict) -> Path:
        destino = raiz / dataset / recurso["url"].rsplit("/", 1)[-1]
        if atualizar or not destino.exists():
            log(f"  baixando {dataset}: {recurso['name']}")
            _baixar(recurso["url"], destino)
        return destino

    for nome, (dataset, padrao) in CATALOGO.items():
        recursos = _recursos_csv(dataset)
        if padrao:
            recursos = [r for r in recursos if re.search(padrao, r["name"].strip())]
        if not recursos:
            raise RuntimeError(f"Nenhum CSV encontrado para {dataset} ({padrao})")
        ins.arquivos[nome] = [obter(dataset, r) for r in recursos]

    disponiveis: dict[str, dict[int, dict]] = {}
    for nome, (dataset, padrao) in POR_PERIODO.items():
        disponiveis[nome] = {}
        for r in _recursos_csv(dataset):
            m = re.search(padrao, r["name"])
            if m:
                disponiveis[nome][periodo_int(int(m.group(1)), int(m.group(2)))] = r
    if periodo_final is None:
        # último semestre que tem turmas E matrículas publicadas
        comuns = set(disponiveis["turmas"]) & set(disponiveis["matriculas"])
        periodo_final = max(p for p in comuns if p % 10 in (1, 2))
    periodos = janela_periodos(periodo_final, anos_janela)
    for p in periodos:
        for nome, (dataset, _) in POR_PERIODO.items():
            if p not in disponiveis[nome]:
                raise RuntimeError(f"{dataset} não tem o período {p}")
            getattr(ins, nome)[p] = obter(dataset, disponiveis[nome][p])

    todos = [c for lst in ins.arquivos.values() for c in lst]
    todos += list(ins.turmas.values()) + list(ins.matriculas.values())
    ins.manifesto = {str(c.relative_to(raiz)).replace("\\", "/"): sha256(c) for c in todos}
    (raiz / "manifesto.json").write_text(json.dumps({
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "periodos": periodos, "arquivos": ins.manifesto,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    return ins, periodos
