import argparse

from tracefood_loja.app import LojaApp


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="TraceFood — Gestão de loja")
    parser.add_argument("--demo", action="store_true", help="Usar dados temporários em memória")
    parser.add_argument("--csv-dir", help="Pasta dos CSV lojas, produtos, lotes e vendas (modo demo)")
    args = parser.parse_args()
    LojaApp(demo=args.demo or bool(args.csv_dir), csv_dir=args.csv_dir).run()
