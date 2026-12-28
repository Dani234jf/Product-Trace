"""Carrega os CSV de eventos numa tabela de preparação removível."""
import csv
import sys
from pathlib import Path

import pyodbc

connection = (
    "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost\\SQLEXPRESS;"
    "DATABASE=TP;Trusted_Connection=yes;TrustServerCertificate=yes;"
)

columns = ("codigo_lote", "ordem", "tipo_evento", "data_hora", "gln_entidade",
           "localizacao", "latitude", "longitude", "temperatura", "documento_tipo",
           "documento_ref", "ordem_corrigida", "observacoes")


def main(folder):
    with pyodbc.connect(connection) as conn:
        cur = conn.cursor()
        if cur.execute("SELECT OBJECT_ID('dbo.TEMP_EVENTOS_CSV')").fetchone()[0] is not None:
            raise SystemExit("TEMP_EVENTOS_CSV já existe; nada foi alterado.")
        cur.execute("CREATE TABLE dbo.TEMP_EVENTOS_CSV (ficheiro nvarchar(60) NOT NULL, "
                    "linha int NOT NULL, " + ", ".join(f"[{c}] nvarchar(max) NULL" for c in columns) + ")")
        for name in ("eventos.csv", "eventos_com_erros.csv"):
            with (folder / name).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, delimiter=";")
                if not set(columns) <= set(reader.fieldnames or []):
                    raise ValueError(f"Cabeçalho inválido em {name}")
                for line, row in enumerate(reader, 2):
                    values = (name, line, *(row[c] or None for c in columns))
                    cur.execute("INSERT INTO dbo.TEMP_EVENTOS_CSV VALUES (" +
                                ",".join("?" for _ in values) + ")", values)
        conn.commit()
        print("Eventos guardados na tabela de preparação TEMP_EVENTOS_CSV.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
