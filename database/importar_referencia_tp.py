"""Importação inicial dos CSV para tabelas de negócio vazias em TP."""
import csv
import sys
from pathlib import Path

import pyodbc


def main(folder):
    def rows(name):
        with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream, delimiter=";"))

    conn = pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost\\SQLEXPRESS;"
        "DATABASE=TP;Trusted_Connection=yes;TrustServerCertificate=yes;"
    )
    try:
        cur = conn.cursor()
        for table in ("PRODUTO", "EMPRESA", "LOJA", "CERTIFICADO", "LOTE", "VENDA"):
            if cur.execute(f"SELECT COUNT(*) FROM dbo.{table}").fetchone()[0]:
                raise ValueError(f"{table} já contém dados. Importação cancelada.")
        products, companies, stores, lots = {}, {}, {}, {}
        for r in rows("produtos"):
            cur.execute("""INSERT INTO PRODUTO
                (EAN,nome,categoria,descricao,unidadeVenda,prazoValidade,tempMin,tempMax,conservacao)
                OUTPUT INSERTED.idp VALUES (?,?,?,?,?,?,?,?,?)""",
                int(r["codigo_ean"]), r["nome"], r["categoria"], r["descricao"], r["unidade"],
                int(r["validade_dias"]), float(r["temp_min"]), float(r["temp_max"]), r["conservacao"])
            products[r["codigo_ean"]] = cur.fetchone()[0]
        for r in rows("fornecedores"):
            cur.execute("""INSERT INTO EMPRESA (GLN,nome,NIPC,pais,morada,tipo)
                OUTPUT INSERTED.ide VALUES (?,?,?,?,?,?)""",
                r["gln"], r["nome"], r["id_fiscal"], r["pais"], r["morada"], r["tipo"])
            companies[r["gln"]] = cur.fetchone()[0]
        for r in rows("lojas"):
            cur.execute("""INSERT INTO LOJA (GLN,codigoInterno,cidade,responsavel)
                OUTPUT INSERTED.idl VALUES (?,?,?,?)""",
                r["gln"], r["codigo_loja"], r["cidade"], r["responsavel"])
            stores[r["codigo_loja"]] = cur.fetchone()[0]
        for r in rows("certificacoes"):
            cur.execute("""INSERT INTO CERTIFICADO (nome,organismoEmissor,dataValidade,numero,ide)
                VALUES (?,?,?,?,?)""", r["certificacao"], r["organismo"], r["validade"],
                r["numero"], companies[r["gln"]])
        for r in rows("lotes"):
            cur.execute("""INSERT INTO LOTE
                (codigo,dataProducao,dataValidade,quantInicial,paisOrigem,idp,ide)
                OUTPUT INSERTED.idl VALUES (?,?,?,?,?,?,?)""",
                r["codigo_lote"], r["data_producao"], r["data_validade"], r["quantidade"],
                r["pais_origem"], products[r["codigo_ean"]], companies[r["gln_produtor"]])
            lots[r["codigo_lote"]] = cur.fetchone()[0]
        for r in rows("vendas"):
            cur.execute("""INSERT INTO VENDA (data_hora,quantidade,preco_unitario,idl,idLoja)
                VALUES (?,?,?,?,?)""", r["data_hora"], r["quantidade"], r["preco_unitario"],
                lots[r["codigo_lote"]], stores[r["codigo_loja"]])
        conn.commit()
        print("Importação de referência e vendas concluída.")
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
