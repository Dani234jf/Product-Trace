import argparse

from tracefood_consulta.app import ConsultaApp
from tracefood_consulta.demo import DemoRepository
from tracefood_consulta.repository import SqlRepository


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TraceFood — Consumidor e administração")
    parser.add_argument("--demo", action="store_true", help="Usar dados temporários")
    parser.add_argument("--csv-dir", help="Pasta dos CSV de rastreabilidade")
    args = parser.parse_args()
    repository = DemoRepository(args.csv_dir) if args.demo or args.csv_dir else SqlRepository()
    ConsultaApp(repository, demo=bool(args.demo or args.csv_dir)).run()
