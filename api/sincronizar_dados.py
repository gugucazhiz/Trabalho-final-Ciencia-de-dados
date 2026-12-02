"""Copia o ranking público do ciclo mais recente do ETL para api/dados/ (gzip).

Uso: python sincronizar_dados.py [real|simulada]
Só ranking_publico.json é copiado: curadoria, pendências e dados brutos ficam fora da API.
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
origem = ciclos[-1] / "ranking_publico.json"
destino = RAIZ / "dados" / "ranking_publico.json.gz"
destino.parent.mkdir(exist_ok=True)
with origem.open("rb") as f, gzip.open(destino, "wb", compresslevel=9) as g:
    shutil.copyfileobj(f, g)
print(f"{origem} -> {destino} ({destino.stat().st_size / 1e6:.1f} MB)")
