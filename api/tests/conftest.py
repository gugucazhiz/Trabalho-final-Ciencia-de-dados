import os
import tempfile

# Banco de relatos temporário (SQLite) para os testes, antes de importar a app
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/relatos-teste.db"
os.environ["RELATOS_SAL"] = "sal-de-teste"
