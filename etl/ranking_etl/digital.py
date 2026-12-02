"""Coleta de transparência na página pública do SIGAA (portal.jsf?siape=...).

Minimização (LGPD): a página embute o currículo Lattes inteiro (inclusive
endereço e local de nascimento). Extraímos SOMENTE: quais campos públicos estão
preenchidos, o link do Lattes, a data de atualização do Lattes e links públicos
declarados (GitHub/YouTube/site). O HTML não é guardado.

Cortesia: 1 requisição por segundo (configurável), User-Agent identificado,
cache por siape com validade, para não recoletar sem necessidade.
"""
from __future__ import annotations

import html as html_lib
import json
import re
import time
import urllib.request
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from .fontes import USER_AGENT

URL_PORTAL = "https://sigaa.ufrn.br/sigaa/public/docente/portal.jsf?siape={}"
_VAZIO = re.compile(r"n[aã]o\s+informad|n[aã]o\s+cadastrad", re.I)
_CANAL = re.compile(r"https?://(?:www\.)?(?:github\.com/[\w.-]+|youtube\.com/[\w@/.-]+|youtu\.be/[\w-]+)",
                    re.I)


def _homepage_pessoal(url: str) -> bool:
    """Homepage do Lattes conta se não for só a raiz de um site institucional."""
    m = re.match(r"https?://([^/\s]+)(/[^\s]*)?$", url.strip())
    if not m:
        return False
    dominio, caminho = m.group(1).lower(), (m.group(2) or "").strip("/")
    institucional = dominio.endswith(".ufrn.br") or dominio.endswith(".gov.br")
    return not (institucional and not caminho)


def _texto(fragmento: str) -> str:
    sem_tags = re.sub(r"<[^>]+>", " ", fragmento)
    return " ".join(html_lib.unescape(sem_tags).split())


def _bloco(html: str, div_id: str) -> str:
    m = re.search(rf'<div id="{div_id}">(.*?)</div>', html, re.S)
    return m.group(1) if m else ""


def _campos_dl(bloco: str) -> dict[str, str]:
    campos = {}
    for dt, dd in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", bloco, re.S):
        campos[_texto(re.sub(r'<span class="info">.*?</span>', "", dt, flags=re.S)).lower()] = dd
    return campos


def _preenchido(dd: str | None) -> bool:
    if dd is None:
        return False
    t = _texto(dd)
    return bool(t) and not _VAZIO.search(t)


def parse_portal(html: str) -> dict:
    """Extrai apenas indicadores de transparência da página pública do docente."""
    perfil = _campos_dl(_bloco(html, "perfil-docente"))

    def achar(prefixo: str) -> str | None:
        return next((v for k, v in perfil.items() if k.startswith(prefixo)), None)

    dd_lattes = achar("currículo lattes") or achar("curriculo lattes")
    m_lattes = re.search(r'href="(https?://lattes\.cnpq\.br/\d+)"', dd_lattes or "")
    formacao_div = _bloco(html, "formacao-academica")
    m_data = re.search(r'"dataatualizacao"\s*:\s*"(\d{8})"', html)
    lattes_data = None
    if m_data:
        try:
            lattes_data = datetime.strptime(m_data.group(1), "%d%m%Y").date().isoformat()
        except ValueError:
            pass
    candidatos = _CANAL.findall(_bloco(html, "perfil-docente"))
    m_home = re.search(r'"homepage"\s*:\s*"([^"]+)"', html)
    if m_lattes and m_home and _homepage_pessoal(m_home.group(1)):
        candidatos.append(m_home.group(1))
    canais = sorted({c.rstrip("/.") for c in candidatos})
    return {
        "tem_descricao": _preenchido(achar("descrição pessoal") or achar("descricao pessoal")),
        "tem_formacao_texto": _preenchido(achar("formação acadêmica/profissional")
                                          or achar("formacao academica/profissional")),
        "tem_areas_interesse": _preenchido(achar("áreas de interesse") or achar("areas de interesse")),
        "tem_lattes": bool(m_lattes),
        "lattes_url": m_lattes.group(1) if m_lattes else None,
        "tem_formacao_cadastrada": bool(formacao_div) and 'class="vazio"' not in formacao_div,
        "lattes_atualizacao": lattes_data if m_lattes else None,
        "canais": "|".join(canais),
        "pagina_valida": 'id="perfil-docente"' in html,
    }


def coletar(siapes: list[str], cache_dir: Path, intervalo: float = 1.0,
            validade_dias: int = 30, log=print) -> pd.DataFrame:
    """Coleta (ou reaproveita do cache) o perfil público de cada siape."""
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    linhas, novos = [], 0
    for i, s in enumerate(siapes, 1):
        arq = cache_dir / f"{s}.json"
        if arq.exists():
            dado = json.loads(arq.read_text(encoding="utf-8"))
            idade = (date.today() - date.fromisoformat(dado["dt_coleta"])).days
            if idade <= validade_dias:
                linhas.append(dado)
                continue
        try:
            req = urllib.request.Request(URL_PORTAL.format(s), headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=40) as r:
                html = r.read().decode("utf-8", "replace")
            dado = parse_portal(html)
        except Exception as e:  # noqa: BLE001 - registra e segue
            dado = {"erro": str(e)[:200], "pagina_valida": False}
        dado.update(siape=s, dt_coleta=date.today().isoformat())
        if dado.get("pagina_valida"):
            arq.write_text(json.dumps(dado, ensure_ascii=False), encoding="utf-8")
        linhas.append(dado)
        novos += 1
        if novos % 100 == 0:
            log(f"  SIGAA: {i}/{len(siapes)} perfis")
        time.sleep(intervalo)
    df = pd.DataFrame(linhas)
    return df[df.get("pagina_valida", False) == True]  # noqa: E712


def ler_cache(cache_dir: Path) -> pd.DataFrame:
    arqs = sorted(Path(cache_dir).glob("*.json"))
    if not arqs:
        return pd.DataFrame()
    return pd.DataFrame([json.loads(a.read_text(encoding="utf-8")) for a in arqs])
