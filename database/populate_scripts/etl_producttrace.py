#!/usr/bin/env python3
"""ETL CSV -> SQL Server ProductTrace.

Requer: Python 3.10+ e pyodbc.
Por omissao, le os CSV em ./csv (relativo a este script).

Variaveis de ambiente:
  SQL_SERVER       (default: localhost)
  SQL_DATABASE     (default: ProductTrace)
  SQL_DRIVER       (default: ODBC Driver 18 for SQL Server)
  SQL_TRUSTED      (default: yes; usar no para SQL Authentication)
  SQL_USER / SQL_PASSWORD (quando SQL_TRUSTED=no)
  SQL_ENCRYPT      (default: yes)
  SQL_TRUST_CERT   (default: yes; em producao configurar certificados corretamente)
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

import pyodbc


REQUIRED_FILES = (
    "fornecedores.csv",
    "certificacoes.csv",
    "lojas.csv",
    "produtos.csv",
    "lotes.csv",
    "eventos.csv",
    "vendas.csv",
    "utilizadores.csv",
    "rececoes.csv",
)


CREATE_SALE_IMPORT_PROC = r"""
CREATE OR ALTER PROCEDURE dbo.usp_RegistarVendaComData
    @idl INT,
    @idLoja INT,
    @data_hora DATETIME2,
    @quantidade DECIMAL(12,3),
    @preco_unitario DECIMAL(10,2)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @recebido DECIMAL(12,3), @vendido DECIMAL(12,3);

    BEGIN TRANSACTION;

    IF NOT EXISTS (SELECT 1 FROM dbo.LOTE WHERE idl = @idl)
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 51001, 'Lote inexistente.', 1;
    END;

    IF EXISTS (SELECT 1 FROM dbo.LOTE WHERE idl = @idl AND estado = 'Recolhido')
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 51002, 'Nao e permitido vender um lote recolhido.', 1;
    END;

    SELECT @recebido = ISNULL(SUM(quantidade), 0)
    FROM dbo.RECECAO WITH (UPDLOCK, HOLDLOCK)
    WHERE idl = @idl
      AND idLoja = @idLoja
      AND data_hora <= @data_hora;

    SELECT @vendido = ISNULL(SUM(quantidade), 0)
    FROM dbo.VENDA WITH (UPDLOCK, HOLDLOCK)
    WHERE idl = @idl
      AND idLoja = @idLoja
      AND data_hora <= @data_hora;

    IF @quantidade <= 0 OR @preco_unitario < 0 OR @quantidade > (@recebido - @vendido)
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 51003, 'Quantidade indisponivel na loja para a data da venda.', 1;
    END;

    INSERT INTO dbo.VENDA (data_hora, quantidade, preco_unitario, idl, idLoja)
    VALUES (@data_hora, @quantidade, @preco_unitario, @idl, @idLoja);

    COMMIT TRANSACTION;
END;
"""


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def read_csv(csv_dir: Path, filename: str) -> list[dict[str, str]]:
    path = csv_dir / filename
    if not path.is_file():
        raise FileNotFoundError(f"Ficheiro CSV em falta: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        if not reader.fieldnames:
            raise ValueError(f"CSV sem cabecalho: {path}")
        return [
            {clean(k): clean(v) for k, v in row.items() if k is not None}
            for row in reader
            if any(clean(v) for v in row.values())
        ]


def require_columns(rows: list[dict[str, str]], filename: str, expected: Iterable[str]) -> None:
    if not rows:
        return
    actual = set(rows[0].keys())
    missing = [column for column in expected if column not in actual]
    if missing:
        raise ValueError(f"{filename}: faltam colunas: {', '.join(missing)}")


def parse_date(value: str, field: str) -> date:
    try:
        return date.fromisoformat(value[:10])
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Data invalida em {field}: {value!r}") from exc


def parse_datetime(value: str, field: str) -> datetime:
    try:
        # Os CSV de exemplo usam ISO local sem fuso horario.
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Data/hora invalida em {field}: {value!r}") from exc


def parse_decimal(value: str, field: str, nullable: bool = False) -> Decimal | None:
    if value == "" and nullable:
        return None
    try:
        return Decimal(value.replace(",", "."))
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"Numero decimal invalido em {field}: {value!r}") from exc


def parse_int(value: str, field: str, nullable: bool = False) -> int | None:
    if value == "" and nullable:
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Numero inteiro invalido em {field}: {value!r}") from exc


def parse_bit(value: str) -> int:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "sim", "yes", "s"}:
        return 1
    if normalized in {"0", "false", "nao", "não", "no", "n", ""}:
        return 0
    raise ValueError(f"Valor BIT invalido: {value!r}")


def connect() -> pyodbc.Connection:
    server = os.getenv("SQL_SERVER", "localhost")
    database = os.getenv("SQL_DATABASE", "ProductTrace")
    driver = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
    trusted = os.getenv("SQL_TRUSTED", "yes").lower() in {"yes", "true", "1"}
    encrypt = os.getenv("SQL_ENCRYPT", "yes")
    trust_cert = os.getenv("SQL_TRUST_CERT", "yes")

    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server}",
        f"DATABASE={database}",
        f"Encrypt={encrypt}",
        f"TrustServerCertificate={trust_cert}",
    ]
    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        user = os.getenv("SQL_USER")
        password = os.getenv("SQL_PASSWORD")
        if not user or password is None:
            raise RuntimeError("Defina SQL_USER e SQL_PASSWORD quando SQL_TRUSTED=no.")
        parts.extend([f"UID={user}", f"PWD={password}"])

    return pyodbc.connect(";".join(parts) + ";", autocommit=False)


def scalar(cursor: pyodbc.Cursor, sql: str, params: tuple = ()) -> Any:
    row = cursor.execute(sql, params).fetchone()
    return None if row is None else row[0]


def fetch_proc_result(cursor: pyodbc.Cursor, sql: str, params: tuple = ()) -> tuple[Any, ...] | None:
    """Executa procedure, devolve a primeira linha e consome todos os resultsets."""
    cursor.execute(sql, params)
    first_row = None
    first_result_seen = False
    while True:
        if cursor.description is not None:
            rows = cursor.fetchall()
            if not first_result_seen:
                first_result_seen = True
                if rows:
                    first_row = tuple(rows[0])
        if not cursor.nextset():
            break
    return first_row


def ensure_procedures(cursor: pyodbc.Cursor) -> None:
    required = ("usp_CriarLote", "usp_RegistarEvento", "usp_ValidarCadeiaLote")
    for proc in required:
        exists = scalar(
            cursor,
            "SELECT COUNT(*) FROM sys.procedures WHERE object_id = OBJECT_ID(?)",
            (f"dbo.{proc}",),
        )
        if not exists:
            raise RuntimeError(
                f"A procedure dbo.{proc} nao existe. Execute primeiro o script SQL de criacao fornecido."
            )
    cursor.execute(CREATE_SALE_IMPORT_PROC)


def build_company_rows(suppliers: list[dict[str, str]], stores: list[dict[str, str]]) -> list[dict[str, str]]:
    """EMPRESA e a tabela-pai tanto de fornecedores como das lojas."""
    companies: dict[str, dict[str, str]] = {}
    for row in suppliers:
        gln = row["gln"]
        companies[gln] = {
            "gln": gln,
            "id_fiscal": row["id_fiscal"],
            "nome": row["nome"],
            "tipo": row["tipo"],
            "pais": row["pais"] or "PT",
            "morada": row["morada"] or "Morada nao indicada",
            "cidade": row.get("cidade", ""),
        }

    for store in stores:
        gln = store["gln"]
        if gln in companies:
            continue
        # NIPC sintetico deterministico (9 digitos), apenas para cumprir a FK EMPRESA -> LOJA.
        nipc = "9" + gln[-8:].zfill(8)
        companies[gln] = {
            "gln": gln,
            "id_fiscal": nipc,
            "nome": f"Loja {store['codigo_loja']} - {store['cidade']}",
            "tipo": "Retalhista",
            "pais": "PT",
            "morada": f"Morada ficticia, {store['cidade']}",
            "cidade": store["cidade"],
        }
    return list(companies.values())


def import_companies(cursor: pyodbc.Cursor, companies: list[dict[str, str]]) -> None:
    for row in companies:
        existing = cursor.execute(
            "SELECT ide, NIPC FROM dbo.EMPRESA WHERE GLN = ?", (row["gln"],)
        ).fetchone()
        if existing:
            continue
        nipc_owner = cursor.execute(
            "SELECT GLN FROM dbo.EMPRESA WHERE NIPC = ?", (row["id_fiscal"],)
        ).fetchone()
        if nipc_owner:
            raise RuntimeError(
                f"NIPC {row['id_fiscal']} ja pertence ao GLN {nipc_owner[0]}; corrija os dados da empresa {row['gln']}."
            )
        cursor.execute(
            """INSERT INTO dbo.EMPRESA (GLN, nome, NIPC, pais, morada, tipo, cidade)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            row["gln"], row["nome"], row["id_fiscal"], row["pais"],
            row["morada"], row["tipo"], row["cidade"] or None,
        )
    print(f"[OK] EMPRESA: {len(companies)} registos verificados/inseridos.")


def import_certificates(cursor: pyodbc.Cursor, rows: list[dict[str, str]]) -> None:
    for row in rows:
        ide = scalar(cursor, "SELECT ide FROM dbo.EMPRESA WHERE GLN = ?", (row["gln"],))
        if ide is None:
            raise RuntimeError(f"Certificacao referencia GLN inexistente: {row['gln']}")
        exists = scalar(
            cursor,
            "SELECT COUNT(*) FROM dbo.CERTIFICADO WHERE ide = ? AND numero = ?",
            (ide, row["numero"]),
        )
        if not exists:
            cursor.execute(
                """INSERT INTO dbo.CERTIFICADO
                   (nome, organismoEmissor, dataValidade, numero, ide)
                   VALUES (?, ?, ?, ?, ?)""",
                row["certificacao"], row["organismo"],
                parse_date(row["validade"], "certificacoes.validade"), row["numero"], ide,
            )
    print(f"[OK] CERTIFICADO: {len(rows)} registos verificados/inseridos.")


def import_stores(cursor: pyodbc.Cursor, rows: list[dict[str, str]]) -> None:
    for row in rows:
        if scalar(cursor, "SELECT COUNT(*) FROM dbo.EMPRESA WHERE GLN = ?", (row["gln"],)) == 0:
            raise RuntimeError(f"A empresa da loja {row['codigo_loja']} ainda nao existe.")
        exists = cursor.execute(
            "SELECT idl FROM dbo.LOJA WHERE codigoInterno = ? OR GLN = ?",
            (row["codigo_loja"], row["gln"]),
        ).fetchone()
        if exists:
            # Nao reutilizar silenciosamente um codigo com outro GLN.
            conflict = cursor.execute(
                "SELECT GLN, codigoInterno FROM dbo.LOJA WHERE codigoInterno = ? OR GLN = ?",
                (row["codigo_loja"], row["gln"]),
            ).fetchone()
            if conflict and (conflict[0] != row["gln"] or conflict[1] != row["codigo_loja"]):
                raise RuntimeError(f"Conflito de codigo/GLN na loja {row['codigo_loja']}.")
            continue
        cursor.execute(
            "INSERT INTO dbo.LOJA (GLN, codigoInterno, cidade, responsavel) VALUES (?, ?, ?, ?)",
            row["gln"], row["codigo_loja"], row["cidade"], row["responsavel"],
        )
    print(f"[OK] LOJA: {len(rows)} registos verificados/inseridos.")


def import_users(cursor: pyodbc.Cursor, rows: list[dict[str, str]]) -> None:
    for row in rows:
        profile = row["perfil"]
        if profile not in {"Administrador", "OperadorFornecedor", "GestorLoja", "Consumidor"}:
            raise ValueError(f"Perfil nao permitido para {row['username']}: {profile}")
        ide = None
        idl = None
        if profile == "OperadorFornecedor":
            ide = scalar(cursor, "SELECT ide FROM dbo.EMPRESA WHERE GLN = ?", (row.get("gln_empresa", ""),))
            if ide is None:
                raise RuntimeError(f"Empresa inexistente para o utilizador {row['username']}.")
        elif profile == "GestorLoja":
            idl = scalar(
                cursor, "SELECT idl FROM dbo.LOJA WHERE codigoInterno = ?", (row.get("codigo_loja", ""),)
            )
            if idl is None:
                raise RuntimeError(f"Loja inexistente para o utilizador {row['username']}.")
        # O esquema obriga Administrador e Consumidor a terem ide/idl NULL.
        if not row.get("password_hash"):
            raise ValueError(f"password_hash vazio para {row['username']}.")
        exists = scalar(cursor, "SELECT COUNT(*) FROM dbo.UTILIZADOR WHERE username = ?", (row["username"],))
        if not exists:
            cursor.execute(
                """INSERT INTO dbo.UTILIZADOR
                   (username, password_hash, perfil, notificacao, ide, idl)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                row["username"], row["password_hash"], profile,
                parse_bit(row.get("notificacao", "1")), ide, idl,
            )
    print(f"[OK] UTILIZADOR: {len(rows)} registos verificados/inseridos.")


def import_products(cursor: pyodbc.Cursor, rows: list[dict[str, str]]) -> None:
    for row in rows:
        values = (
            row["nome"], row["categoria"], row.get("descricao") or None,
            row["unidade"], parse_int(row["validade_dias"], "produtos.validade_dias"),
            parse_decimal(row["temp_min"], "produtos.temp_min"),
            parse_decimal(row["temp_max"], "produtos.temp_max"), row["conservacao"],
        )
        existing_id = scalar(cursor, "SELECT idp FROM dbo.PRODUTO WHERE EAN = ?", (int(row["codigo_ean"]),))
        if existing_id is None:
            cursor.execute(
                """INSERT INTO dbo.PRODUTO
                   (EAN, nome, categoria, descricao, unidadeVenda, prazoValidade,
                    tempMin, tempMax, conservacao)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                int(row["codigo_ean"]), *values,
            )
        else:
            cursor.execute(
                """UPDATE dbo.PRODUTO
                   SET nome=?, categoria=?, descricao=?, unidadeVenda=?, prazoValidade=?,
                       tempMin=?, tempMax=?, conservacao=?
                   WHERE EAN=?""",
                *values, int(row["codigo_ean"]),
            )
    print(f"[OK] PRODUTO: {len(rows)} registos verificados/inseridos/atualizados.")


def operator_for_company(cursor: pyodbc.Cursor, gln: str) -> int:
    row = cursor.execute(
        """
        SELECT TOP (1) U.idu
        FROM dbo.UTILIZADOR U
        INNER JOIN dbo.EMPRESA E ON E.ide = U.ide
        WHERE E.GLN = ?
          AND U.perfil = 'OperadorFornecedor'
        ORDER BY U.idu
        """,
        (gln,),
    ).fetchone()

    if row is not None:
        return int(row[0])

    # Sem operador da empresa, utilizar o administrador da importação.
    admin_id = scalar(
        cursor,
        """
        SELECT TOP (1) idu
        FROM dbo.UTILIZADOR
        WHERE perfil = 'Administrador'
        ORDER BY idu
        """,
    )

    if admin_id is None:
        raise RuntimeError(
            f"Não existe operador para o GLN {gln} nem administrador "
            "para executar a importação."
        )

    return int(admin_id)


def import_lots(cursor: pyodbc.Cursor, rows: list[dict[str, str]]) -> dict[str, int]:
    lot_ids: dict[str, int] = {}
    for row in rows:
        code = row["codigo_lote"]
        current_id = scalar(cursor, "SELECT idl FROM dbo.LOTE WHERE codigo = ?", (code,))
        if current_id is None:
            ean = int(row["codigo_ean"])
            gln = row["gln_produtor"]
            company_id = scalar(
                cursor,
                "SELECT ide FROM dbo.EMPRESA WHERE GLN = ?",
                (gln,),
            )

            if company_id is None:
                raise RuntimeError(
                    f"Empresa produtora inexistente para o lote {code}: {gln}"
                )

            user_id = operator_for_company(cursor, gln)

            fetch_proc_result(
                cursor,
                """
                EXEC dbo.usp_CriarLote
                @codigo=?,
                @EAN=?,
                @dataProducao=?,
                @dataValidade=?,
                @quantInicial=?,
                @paisOrigem=?,
                @idu=?,
                @ideProdutor=?
                """,
                (
                    code,
                    ean,
                    parse_date(row["data_producao"], "lotes.data_producao"),
                    parse_date(row["data_validade"], "lotes.data_validade"),
                    parse_decimal(row["quantidade"], "lotes.quantidade"),
                    row["pais_origem"],
                    user_id,
                    int(company_id),
                ),
            )
            current_id = scalar(cursor, "SELECT idl FROM dbo.LOTE WHERE codigo = ?", (code,))
        if current_id is None:
            raise RuntimeError(f"A procedure nao criou o lote {code}.")
        lot_ids[code] = int(current_id)
    print(f"[OK] LOTE: {len(lot_ids)} registos verificados/criados com usp_CriarLote.")
    return lot_ids


def resolve_event_user(cursor: pyodbc.Cursor, gln: str) -> int:
    return operator_for_company(cursor, gln)


def import_events(cursor: pyodbc.Cursor, rows: list[dict[str, str]], lot_ids: dict[str, int]) -> None:
    ordered = sorted(rows, key=lambda r: (r["codigo_lote"], int(r["ordem"])))
    event_id_by_order: dict[tuple[str, int], int] = {}

    for row in ordered:
        lot_code = row["codigo_lote"]
        if lot_code not in lot_ids:
            raise RuntimeError(f"Evento referencia lote inexistente: {lot_code}")
        lot_id = lot_ids[lot_code]
        order = int(row["ordem"])
        existing_id = scalar(
            cursor, "SELECT ide FROM dbo.EVENTO WHERE idl = ? AND ordem = ?", (lot_id, order)
        )

        if existing_id is not None:
            event_id = int(existing_id)
        else:
            gln = row.get("gln_entidade") or scalar(
                cursor,
                "SELECT E.GLN FROM dbo.LOTE L INNER JOIN dbo.EMPRESA E ON E.ide=L.ide WHERE L.idl=?",
                (lot_id,),
            )
            company_id = scalar(cursor, "SELECT ide FROM dbo.EMPRESA WHERE GLN = ?", (gln,))
            if company_id is None:
                raise RuntimeError(f"Evento {lot_code}/{order}: GLN de entidade inexistente ({gln}).")
            user_id = resolve_event_user(cursor, gln)
            corrected_order = parse_int(row.get("ordem_corrigida", ""), "eventos.ordem_corrigida", nullable=True)
            corrected_event_id = None
            correction_reason = None
            event_type = row["tipo_evento"]
            if event_type in {"Correção", "Correcao"}:
                event_type = "Correcao"  # valor exigido pelo CHECK da tabela EVENTO
                if corrected_order is None:
                    raise ValueError(f"Evento de correcao {lot_code}/{order} sem ordem_corrigida.")
                corrected_event_id = event_id_by_order.get((lot_code, corrected_order))
                if corrected_event_id is None:
                    corrected_event_id = scalar(
                        cursor,
                        "SELECT ide FROM dbo.EVENTO WHERE idl = ? AND ordem = ?",
                        (lot_id, corrected_order),
                    )
                if corrected_event_id is None:
                    raise RuntimeError(
                        f"Evento {lot_code}/{order}: a ordem corrigida {corrected_order} ainda nao existe. "
                        "Ordene os eventos para que o evento original seja importado primeiro."
                    )
                correction_reason = row.get("observacoes") or "Correcao importada do CSV"

            location = row.get("localizacao") or "Localizacao nao indicada"
            fetch_proc_result(
                cursor,
                """EXEC dbo.usp_RegistarEvento
                   @tipo=?, @dataHora=?, @localizacao=?, @latitude=?, @longitude=?,
                   @temperatura=?, @observacoes=?, @ordem=?, @idEmpresa=?, @idl=?, @idu=?,
                   @idEventocorrigido=?, @motivoCorrecao=?, @papel=?""",
                (
                    event_type,
                    parse_datetime(row["data_hora"], "eventos.data_hora"),
                    location,
                    parse_decimal(row.get("latitude", ""), "eventos.latitude", nullable=True),
                    parse_decimal(row.get("longitude", ""), "eventos.longitude", nullable=True),
                    parse_decimal(row.get("temperatura", ""), "eventos.temperatura", nullable=True),
                    row.get("observacoes") or None,
                    order, int(company_id), lot_id, user_id,
                    corrected_event_id, correction_reason, "OperadorFornecedor",
                ),
            )
            event_id = scalar(
                cursor, "SELECT ide FROM dbo.EVENTO WHERE idl = ? AND ordem = ?", (lot_id, order)
            )
            if event_id is None:
                raise RuntimeError(f"A procedure nao criou o evento {lot_code}/{order}.")
            event_id = int(event_id)

        event_id_by_order[(lot_code, order)] = event_id

        doc_type = row.get("documento_tipo", "")
        doc_ref = row.get("documento_ref", "")
        if bool(doc_type) != bool(doc_ref):
            raise ValueError(
                f"Evento {lot_code}/{order}: documento_tipo e documento_ref devem estar ambos preenchidos ou vazios."
            )
        if doc_type and doc_ref:
            doc_id = scalar(
                cursor,
                "SELECT idd FROM dbo.DOCUMENTO WHERE tipo = ? AND referencia = ?",
                (doc_type, doc_ref),
            )
            if doc_id is None:
                cursor.execute(
                    "INSERT INTO dbo.DOCUMENTO (tipo, referencia) VALUES (?, ?)",
                    doc_type, doc_ref,
                )
                doc_id = scalar(
                    cursor,
                    "SELECT idd FROM dbo.DOCUMENTO WHERE tipo = ? AND referencia = ?",
                    (doc_type, doc_ref),
                )
            if scalar(
                cursor,
                "SELECT COUNT(*) FROM dbo.EVENTO_DOCUMENTO WHERE ide = ? AND idd = ?",
                (event_id, doc_id),
            ) == 0:
                cursor.execute(
                    "INSERT INTO dbo.EVENTO_DOCUMENTO (ide, idd) VALUES (?, ?)",
                    event_id, doc_id,
                )

    # Deteta dados inconsistentes de importacoes parciais: todos os eventos devem ter bloco.
    missing_ledger = scalar(
        cursor,
        """SELECT COUNT(*) FROM dbo.EVENTO E
           LEFT JOIN dbo.BOOKLEDGER B ON B.ide = E.ide
           WHERE E.idl IN (SELECT idl FROM dbo.LOTE WHERE codigo IN ("""
        + ",".join("?" for _ in lot_ids)
        + ")) AND B.idb IS NULL",
        tuple(lot_ids.keys()),
    ) if lot_ids else 0
    if missing_ledger:
        raise RuntimeError(
            f"Existem {missing_ledger} evento(s) sem bloco BOOKLEDGER. A cadeia nao pode ser validada; verifique a importacao anterior."
        )
    print(f"[OK] EVENTO/DOCUMENTO: {len(ordered)} eventos verificados/registados via usp_RegistarEvento.")


def import_receipts(cursor: pyodbc.Cursor, rows: list[dict[str, str]], lot_ids: dict[str, int]) -> None:
    for row in rows:
        lot_id = lot_ids.get(row["codigo_lote"])
        if lot_id is None:
            lot_id = scalar(cursor, "SELECT idl FROM dbo.LOTE WHERE codigo = ?", (row["codigo_lote"],))
        store_id = scalar(
            cursor, "SELECT idl FROM dbo.LOJA WHERE codigoInterno = ?", (row["codigo_loja"],)
        )
        if lot_id is None or store_id is None:
            raise RuntimeError(
                f"Rececao referencia lote/loja inexistente: {row['codigo_lote']} / {row['codigo_loja']}"
            )
        receipt_dt = parse_datetime(row["data_hora"], "rececoes.data_hora")
        qty = parse_decimal(row["quantidade"], "rececoes.quantidade")
        exists = scalar(
            cursor,
            """SELECT COUNT(*) FROM dbo.RECECAO
               WHERE idl=? AND idLoja=? AND data_hora=? AND quantidade=?""",
            (lot_id, store_id, receipt_dt, qty),
        )
        if not exists:
            cursor.execute(
                "INSERT INTO dbo.RECECAO (data_hora, quantidade, idl, idLoja) VALUES (?, ?, ?, ?)",
                receipt_dt, qty, lot_id, store_id,
            )
    print(f"[OK] RECECAO: {len(rows)} registos verificados/inseridos.")


def import_sales(cursor: pyodbc.Cursor, rows: list[dict[str, str]], lot_ids: dict[str, int]) -> None:
    ordered = sorted(
        rows,
        key=lambda r: (r["data_hora"], r["codigo_lote"], r["codigo_loja"])
    )

    for row in ordered:
        lot_code = row["codigo_lote"]
        store_code = row["codigo_loja"]

        try:
            lot_id = lot_ids.get(lot_code)
            if lot_id is None:
                lot_id = scalar(
                    cursor,
                    "SELECT idl FROM dbo.LOTE WHERE codigo = ?",
                    (lot_code,)
                )

            store_id = scalar(
                cursor,
                "SELECT idl FROM dbo.LOJA WHERE codigoInterno = ?",
                (store_code,)
            )

            if lot_id is None or store_id is None:
                raise RuntimeError(
                    f"ID inexistente: lote={lot_id}, loja={store_id}"
                )

            sale_dt = parse_datetime(row["data_hora"], "vendas.data_hora")
            qty = parse_decimal(row["quantidade"], "vendas.quantidade")
            price = parse_decimal(row["preco_unitario"], "vendas.preco_unitario")

            exists = scalar(
                cursor,
                """SELECT COUNT(*) FROM dbo.VENDA
                   WHERE idl=? AND idLoja=? AND data_hora=?
                   AND quantidade=? AND preco_unitario=?""",
                (lot_id, store_id, sale_dt, qty, price)
            )

            if exists:
                continue

            fetch_proc_result(
                cursor,
                """EXEC dbo.usp_RegistarVendaComData
                   @idl=?, @idLoja=?, @data_hora=?,
                   @quantidade=?, @preco_unitario=?""",
                (lot_id, store_id, sale_dt, qty, price)
            )

        except Exception as exc:
            raise RuntimeError(
                f"Erro na venda: lote={lot_code}, loja={store_code}, "
                f"data={row.get('data_hora')}, "
                f"quantidade={row.get('quantidade')}. Detalhe: {exc}"
            ) from exc

    print(f"[OK] VENDA: {len(ordered)} registos verificados/importados.")

def audit_lots(cursor: pyodbc.Cursor, lots: list[dict[str, str]], users: list[dict[str, str]]) -> None:
    # O esquema nao associa Administrador a EMPRESA. Usamos o username convencionado
    # admin_<GLN> no CSV para selecionar o administrador que representa cada empresa.
    admin_by_gln = {
        row.get("gln_empresa", ""): row["username"]
        for row in users
        if row.get("perfil") == "Administrador" and row.get("gln_empresa")
    }
    audited: set[str] = set()
    for row in lots:
        lot_code = row["codigo_lote"]
        if lot_code in audited:
            continue
        audited.add(lot_code)
        gln = row["gln_produtor"]
        username = admin_by_gln.get(gln)
        if username:
            admin_id = scalar(
                cursor,
                "SELECT idu FROM dbo.UTILIZADOR WHERE username=? AND perfil='Administrador'",
                (username,),
            )
        else:
            admin_id = scalar(
                cursor,
                "SELECT TOP (1) idu FROM dbo.UTILIZADOR WHERE perfil='Administrador' ORDER BY idu",
            )
        if admin_id is None:
            raise RuntimeError("Nao existe qualquer utilizador Administrador para validar o BookLedger.")
        lot_id = scalar(cursor, "SELECT idl FROM dbo.LOTE WHERE codigo = ?", (lot_code,))
        fetch_proc_result(
            cursor,
            "EXEC dbo.usp_ValidarCadeiaLote @idl=?, @idu=?",
            (lot_id, admin_id),
        )
    print(f"[OK] AUDITORIA: cadeia BookLedger validada para {len(audited)} lote(s).")


def main() -> int:
    parser = argparse.ArgumentParser(description="Importa os CSV para a base de dados ProductTrace.")
    parser.add_argument(
        "--csv-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "csv",
        help="Pasta dos CSV (por omissao: ./csv junto ao script).",
    )
    args = parser.parse_args()
    csv_dir = args.csv_dir.resolve()

    missing = [name for name in REQUIRED_FILES if not (csv_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Faltam ficheiros na pasta {csv_dir}: {', '.join(missing)}"
        )

    # Ler e validar todos os ficheiros antes de abrir a ligacao SQL.
    suppliers = read_csv(csv_dir, "fornecedores.csv")
    certificates = read_csv(csv_dir, "certificacoes.csv")
    stores = read_csv(csv_dir, "lojas.csv")
    products = read_csv(csv_dir, "produtos.csv")
    lots = read_csv(csv_dir, "lotes.csv")
    events = read_csv(csv_dir, "eventos.csv")
    sales = read_csv(csv_dir, "vendas.csv")
    users = read_csv(csv_dir, "utilizadores.csv")
    receipts = read_csv(csv_dir, "rececoes.csv")

    require_columns(suppliers, "fornecedores.csv", ["gln", "id_fiscal", "nome", "tipo", "pais", "morada", "cidade"])
    require_columns(certificates, "certificacoes.csv", ["gln", "certificacao", "organismo", "numero", "validade"])
    require_columns(stores, "lojas.csv", ["codigo_loja", "gln", "cidade", "responsavel"])
    require_columns(products, "produtos.csv", ["codigo_ean", "nome", "categoria", "descricao", "unidade", "validade_dias", "temp_min", "temp_max", "conservacao"])
    require_columns(lots, "lotes.csv", ["codigo_lote", "codigo_ean", "data_producao", "data_validade", "quantidade", "pais_origem", "gln_produtor"])
    require_columns(events, "eventos.csv", ["codigo_lote", "ordem", "tipo_evento", "data_hora", "gln_entidade", "localizacao", "latitude", "longitude", "temperatura", "documento_tipo", "documento_ref", "ordem_corrigida", "observacoes"])
    require_columns(sales, "vendas.csv", ["codigo_lote", "codigo_loja", "data_hora", "quantidade", "preco_unitario"])
    require_columns(users, "utilizadores.csv", ["username", "password_hash", "perfil", "notificacao", "gln_empresa", "codigo_loja"])
    require_columns(receipts, "rececoes.csv", ["codigo_lote", "codigo_loja", "data_hora", "quantidade"])

    connection = connect()
    try:
        cursor = connection.cursor()
        ensure_procedures(cursor)
        connection.commit()

        companies = build_company_rows(suppliers, stores)
        import_companies(cursor, companies)
        connection.commit()

        import_certificates(cursor, certificates)
        import_stores(cursor, stores)
        connection.commit()

        import_users(cursor, users)
        connection.commit()

        import_products(cursor, products)
        connection.commit()

        lot_ids = import_lots(cursor, lots)
        connection.commit()

        import_events(cursor, events, lot_ids)
        connection.commit()

        import_receipts(cursor, receipts, lot_ids)
        connection.commit()

        import_sales(cursor, sales, lot_ids)
        connection.commit()

        audit_lots(cursor, lots, users)
        connection.commit()

        print("\nImportacao ProductTrace concluida com sucesso.")
        return 0
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"\n[ERRO] {error}", file=sys.stderr)
        raise SystemExit(1)
