"""Lançador local das aplicações."""
import os
import runpy
import sys
from pathlib import Path

root = Path(__file__).resolve().parent

if len(sys.argv) != 2 or sys.argv[1] not in ("fornecedor", "loja", "administrador"):
    raise SystemExit("Uso: python iniciar_tp_temporario.py fornecedor|loja|administrador")

app = sys.argv[1]
folder = root / "apps" / app
sys.path.insert(0, str(folder))
os.chdir(folder)

sys.argv = [str(folder / "main.py")]
runpy.run_path(str(folder / "main.py"), run_name="__main__")
