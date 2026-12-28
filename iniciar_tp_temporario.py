"""Lançador local para usar TP sem alterar a configuração das aplicações."""
import os
import runpy
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
connection = (
    "DRIVER={ODBC Driver 18 for SQL Server};"
    "SERVER=localhost\\SQLEXPRESS;DATABASE=TP;"
    "Trusted_Connection=yes;TrustServerCertificate=yes;"
)

if len(sys.argv) != 2 or sys.argv[1] not in ("fornecedor", "loja"):
    raise SystemExit("Uso: python iniciar_tp_temporario.py fornecedor|loja")

app = sys.argv[1]
os.environ["PRODUCTTRACE_CONNECTION_STRING"] = connection
folder = root / "apps" / app
sys.path.insert(0, str(folder))
os.chdir(folder)

runpy.run_path(str(folder / "main.py"), run_name="__main__")
