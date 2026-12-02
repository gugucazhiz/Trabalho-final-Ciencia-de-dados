"""Copia o ciclo mais recente do ETL para api/dados/ (gzip).

Uso: python sincronizar_dados.py [real|simulada]
Copia ranking_publico.json e disciplinas.json (disciplinas lecionadas, para os relatos de aprovação).
"""
import gzip
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
fonte = sys.argv[1] if len(sys.argv) > 1 else "real"
ciclos = sorted((RAIZ.parent / "data" / "curated" / fonte).glob("ciclo_*"))
if not ciclos:
    sys.exit(f"Nenhum ciclo em data/curated/{fonte}. Rode o pipeline do ETL antes.")
(RAIZ / "dados").mkdir(exist_ok=True)
for nome in ("ranking_publico.json", "disciplinas.json"):
    origem = ciclos[-1] / nome
    if not origem.exists():
        print(f"(sem {nome} em {ciclos[-1]})")
        continue
    destino = RAIZ / "dados" / f"{nome}.gz"
    with origem.open("rb") as f, gzip.open(destino, "wb", compresslevel=9) as g:
        shutil.copyfileobj(f, g)
    print(f"{origem} -> {destino} ({destino.stat().st_size / 1e6:.1f} MB)")
