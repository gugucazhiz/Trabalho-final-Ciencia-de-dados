"""Gera os dois pacotes de entrega para o grupo.

  python entrega/empacotar.py
    -> entrega/ranking-docentes-site-<ciclo>.zip     (site compilado + scripts de abertura)
    -> entrega/ranking-docentes-projeto-<ciclo>.zip  (código, docs, curadoria; sem dados brutos/dependências)

Rode `npm run build` em web/ antes, para o site refletir o último ciclo.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ENTREGA = RAIZ / "entrega"
MODELOS = ENTREGA / "modelos"

IGNORAR_DIRS = {"node_modules", ".next", "out", "__pycache__", ".pytest_cache", ".git", "data"}
IGNORAR_ARQS = {"tsconfig.tsbuildinfo", "next-env.d.ts"}


def ciclo_atual() -> str:
    ciclos = sorted((RAIZ / "data" / "curated" / "real").glob("ciclo_*"))
    return ciclos[-1].name.replace("ciclo_", "") if ciclos else "sem-ciclo"


def adicionar_arvore(z: zipfile.ZipFile, origem: Path, destino: str, ignorar_dirs=IGNORAR_DIRS) -> int:
    n = 0
    for p in sorted(origem.rglob("*")):
        rel = p.relative_to(origem)
        if any(parte in ignorar_dirs for parte in rel.parts[:-1] + ((rel.parts[-1],) if p.is_dir() else ())):
            continue
        if p.is_file() and p.name not in IGNORAR_ARQS and p.suffix not in {".pyc", ".zip"}:
            z.write(p, f"{destino}/{rel.as_posix()}")
            n += 1
    return n


def site(ciclo: str) -> Path:
    out = RAIZ / "web" / "out"
    if not (out / "index.html").exists():
        raise SystemExit("web/out não existe: rode `npm run build` em web/ antes.")
    alvo = ENTREGA / f"ranking-docentes-site-{ciclo}.zip"
    with zipfile.ZipFile(alvo, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        n = adicionar_arvore(z, out, "ranking-docentes-site/site", ignorar_dirs={"__pycache__"})
        z.write(MODELOS / "LEIA-ME-site.txt", "ranking-docentes-site/LEIA-ME.txt")
        z.write(MODELOS / "abrir-site-windows.bat", "ranking-docentes-site/abrir-site-windows.bat")
        info = zipfile.ZipInfo("ranking-docentes-site/abrir-site-mac-linux.sh")
        info.external_attr = 0o755 << 16  # executável no Mac/Linux
        z.writestr(info, (MODELOS / "abrir-site-mac-linux.sh").read_text(encoding="utf-8").replace("\r\n", "\n"))
    print(f"{alvo.name}: {n} arquivos do site, {alvo.stat().st_size / 1e6:.1f} MB")
    return alvo


def projeto(ciclo: str) -> Path:
    alvo = ENTREGA / f"ranking-docentes-projeto-{ciclo}.zip"
    base = "ranking-docentes-projeto"
    with zipfile.ZipFile(alvo, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        n = 0
        for pasta in ("api", "etl", "web", "sql", "docs"):
            n += adicionar_arvore(z, RAIZ / pasta, f"{base}/{pasta}", ignorar_dirs=IGNORAR_DIRS | {".venv"})
        z.write(RAIZ / "render.yaml", f"{base}/render.yaml")
        n += 1
        # web/public/data é gerado pelo ETL (npm run sync-data)
        for nome in z.namelist():
            assert "/public/data/" not in nome, nome
        n += adicionar_arvore(z, RAIZ / "data" / "raw" / "real" / "sigaa_perfis",
                              f"{base}/data/raw/real/sigaa_perfis", ignorar_dirs=set())
        z.write(RAIZ / ".gitignore", f"{base}/.gitignore")
        z.write(MODELOS / "LEIA-ME-projeto.md", f"{base}/LEIA-ME.md")
        n += 2
    print(f"{alvo.name}: {n} arquivos, {alvo.stat().st_size / 1e6:.1f} MB")
    return alvo


if __name__ == "__main__":
    c = ciclo_atual()
    site(c)
    projeto(c)
