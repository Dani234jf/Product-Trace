import csv
from decimal import Decimal, InvalidOperation
from datetime import datetime

from apps.common.database import get_connection


class DBService:

    def __init__(self):
        pass

    def fetchOne(self, query, params=()):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)

            row = cursor.fetchone()

            if row is None:
                return None

            columns = [column[0] for column in cursor.description]
            return dict(zip(columns, row))

        finally:
            conn.close()

    def fetchAll(self, query, params=()):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)

            columns = [column[0] for column in cursor.description]

            return [
                dict(zip(columns, row))
                for row in cursor.fetchall()
            ]

        finally:
            conn.close()

    def execute(self, query, params=()):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_lots(self, user):
        return self.fetchAll("""
            SELECT
                L.codigo,
                P.nome,
                P.ean,
                L.dataProducao,
                L.dataValidade,
                L.quantInicial,
                L.estado
            FROM LOTE L
            INNER JOIN PRODUTO P ON L.idp = P.idp
            WHERE L.ide = ?
        """, (user["ide"],))

    def get_events(self, user):
        return self.fetchAll("""
            SELECT
                E.ide AS idEvento,
                E.tipo,
                E.dataHora,
                E.localizacao,
                E.temperatura,
                E.idl,
                L.codigo AS lote
            FROM EVENTO E
            INNER JOIN LOTE L ON E.idl = L.idl
            WHERE E.idEmpresa = ?
            ORDER BY E.dataHora DESC
        """, (user["ide"],))

    def get_alerts(self, user):
        return self.fetchAll("""
            SELECT
                L.codigo AS codigo,
                A.motivo,
                A.prioridade,
                A.gravidade,
                A.estado,
                A.data_hora
            FROM ALERTA A
            INNER JOIN LOTE L ON A.idl = L.idl
            WHERE L.ide = ?
            ORDER BY A.data_hora DESC
        """, (user["ide"],))

    def add_lot(self, data, user):
        conn = get_connection()

        try:
            cursor = conn.cursor()

            cursor.execute("""
                EXEC dbo.usp_CriarLote
                    @codigo = ?,
                    @EAN = ?,
                    @dataProducao = ?,
                    @dataValidade = ?,
                    @quantInicial = ?,
                    @paisOrigem = ?,
                    @idu = ?
            """, (
                data["code"],
                int(data["ean"]),
                data["production"],
                data["expiry"],
                Decimal(str(data["quantity"])),
                data["country"],
                user["idu"]
            ))

            while cursor.description is None:
                if not cursor.nextset():
                    raise RuntimeError(
                        "A procedure não devolveu o lote criado."
                    )

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError(
                    "A procedure não confirmou a criação do lote."
                )

            columns = [column[0] for column in cursor.description]
            result = dict(zip(columns, row))

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def add_event(self, data, user):
        conn = get_connection()

        try:
            cursor = conn.cursor()

            # Confirmar que o lote pertence à empresa autenticada.
            cursor.execute("""
                SELECT idl
                FROM LOTE
                WHERE codigo = ?
                  AND ide = ?
            """, (data["lot"], user["ide"]))

            lot = cursor.fetchone()

            if lot is None:
                raise ValueError(
                    "O lote selecionado não pertence à tua empresa."
                )

            idl = lot[0]

            # Determinar a próxima ordem do evento.
            cursor.execute("""
                SELECT ISNULL(MAX(ordem), 0) + 1
                FROM EVENTO
                WHERE idl = ?
            """, (idl,))

            ordem = cursor.fetchone()[0]

            data_hora = datetime.strptime(
                data["date"], "%d/%m/%Y %H:%M"
            )

            temperatura = Decimal(
                data["temperature"].replace(",", ".")
            )

            id_evento_corrigido = data.get("idEventocorrigido")
            motivo_correcao = data.get("motivoCorrecao")

            # Validar que o evento a corrigir pertence ao mesmo lote.
            if id_evento_corrigido is not None:
                cursor.execute("""
                    SELECT ide
                    FROM EVENTO
                    WHERE ide = ?
                      AND idl = ?
                      AND idEmpresa = ?
                """, (
                    id_evento_corrigido,
                    idl,
                    user["ide"]
                ))

                if cursor.fetchone() is None:
                    raise ValueError(
                        "O evento selecionado não pertence ao lote."
                    )

                if not motivo_correcao or not motivo_correcao.strip():
                    raise ValueError(
                        "Indica o motivo da correção."
                    )

            cursor.execute("""
                EXEC dbo.usp_RegistarEvento
                    @tipo = ?,
                    @dataHora = ?,
                    @localizacao = ?,
                    @latitude = NULL,
                    @longitude = NULL,
                    @temperatura = ?,
                    @observacoes = NULL,
                    @ordem = ?,
                    @idEmpresa = ?,
                    @idl = ?,
                    @idu = ?,
                    @idEventocorrigido = ?,
                    @motivoCorrecao = ?,
                    @papel = NULL
            """, (
                data["type"],
                data_hora,
                data["location"],
                temperatura,
                ordem,
                user["ide"],
                idl,
                user["idu"],
                id_evento_corrigido,
                motivo_correcao
            ))

            # Encontrar o SELECT devolvido pela procedure.
            while cursor.description is None:
                if not cursor.nextset():
                    raise RuntimeError(
                        "A procedure não confirmou o registo do evento."
                    )

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError(
                    "A base de dados não confirmou o evento."
                )

            conn.commit()
            return result

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()


    def get_documents(self, user):
        """Devolve os documentos associados aos eventos da empresa."""

        return self.fetchAll("""
            SELECT
                D.idd,
                D.tipo,
                D.referencia,
                D.hashFicheiro,
                E.ide AS idEvento,
                E.tipo AS eventoTipo,
                E.dataHora,
                L.codigo AS lote
            FROM DOCUMENTO D
            INNER JOIN EVENTO_DOCUMENTO ED
                ON D.idd = ED.idd
            INNER JOIN EVENTO E
                ON ED.ide = E.ide
            INNER JOIN LOTE L
                ON E.idl = L.idl
            WHERE E.idEmpresa = ?
            ORDER BY D.idd DESC
        """, (user["ide"],))


    def add_document(self, data, user):
        conn = get_connection()

        try:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT ide
                FROM EVENTO
                WHERE ide = ?
                AND idEmpresa = ?
            """, (data["event_id"], user["ide"]))

            if cursor.fetchone() is None:
                raise ValueError(
                    "O evento não existe ou não pertence à tua empresa."
                )

            cursor.execute("""
                INSERT INTO DOCUMENTO (
                    tipo,
                    referencia,
                    dataEmissao,
                    entidadeEmissora,
                    hashFicheiro
                )
                OUTPUT INSERTED.idd
                VALUES (?, ?, NULL, NULL, ?)
            """, (
                data["kind"],
                data["reference"],
                data["hash"]
            ))

            row = cursor.fetchone()

            if row is None:
                raise RuntimeError("Não foi possível obter o ID do documento.")

            idd = row[0]

            cursor.execute("""
                INSERT INTO EVENTO_DOCUMENTO (ide, idd)
                VALUES (?, ?)
            """, (data["event_id"], idd))

            conn.commit()
            return idd

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def import_csv_preview(self, path, user):
        """
        Lê e valida o CSV sem inserir dados na BD.

        Devolve:
            (linhas_validas, erros)
        """
        required_columns = {
            "codigo_lote",
            "ordem",
            "tipo_evento",
            "data_hora",
            "gln_entidade",
            "localizacao"
        }

        valid_rows = []
        errors = []
        seen_orders = set()

        company = self.fetchOne("""
            SELECT GLN
            FROM EMPRESA
            WHERE ide = ?
        """, (user["ide"],))

        if company is None:
            raise ValueError("A empresa do utilizador não existe.")

        company_gln = str(company["GLN"]).strip()

        with open(path, "r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, delimiter=";")

            if not reader.fieldnames:
                raise ValueError("O ficheiro CSV está vazio ou não tem cabeçalho.")

            reader.fieldnames = [
                name.strip() if name else ""
                for name in reader.fieldnames
            ]

            missing = required_columns - set(reader.fieldnames)

            if missing:
                raise ValueError(
                    "Faltam colunas obrigatórias: "
                    + ", ".join(sorted(missing))
                )

            for line, raw in enumerate(reader, start=2):
                try:
                    row = {
                        (key.strip() if key else ""):
                        (value.strip() if value else "")
                        for key, value in raw.items()
                        if key is not None
                    }

                    # Campos obrigatórios.
                    for field in required_columns:
                        if not row.get(field):
                            raise ValueError(
                                f"Campo obrigatório vazio: {field}"
                            )

                    # A empresa só pode importar eventos em seu nome.
                    gln = row["gln_entidade"]

                    if gln != company_gln:
                        raise ValueError(
                            f"O GLN {gln} não corresponde à empresa "
                            f"autenticada ({company_gln})."
                        )

                    # Ordem do evento.
                    try:
                        order = int(row["ordem"])
                    except ValueError:
                        raise ValueError("A ordem tem de ser um número inteiro.")

                    if order <= 0:
                        raise ValueError("A ordem tem de ser superior a zero.")

                    # Data/hora no formato ISO do CSV.
                    try:
                        event_date = datetime.fromisoformat(
                            row["data_hora"].replace("Z", "+00:00")
                        )
                    except ValueError:
                        raise ValueError(
                            "Data inválida. Usa o formato "
                            "AAAA-MM-DDTHH:MM:SS."
                        )

                    # Localização.
                    location = row["localizacao"]

                    if len(location) > 250:
                        raise ValueError(
                            "A localização excede os 250 caracteres."
                        )

                    event_type = row["tipo_evento"]

                    allowed_event_types = {
                        "Armazenamento",
                        "Captura",
                        "Correcao",
                        "Embalamento",
                        "Expedicao",
                        "Producao",
                        "Recepcao",
                        "Recolha",
                        "Transformacao",
                        "Transporte",
                        "Venda"
                    }

                    if event_type not in allowed_event_types:
                        raise ValueError(
                            f"Tipo de evento inválido: '{event_type}'. "
                            f"Valores permitidos: {', '.join(sorted(allowed_event_types))}."
                        )

                    # Resolver lote pertencente à empresa autenticada.
                    lot = self.fetchOne("""
                        SELECT idl
                        FROM LOTE
                        WHERE codigo = ?
                        AND ide = ?
                    """, (row["codigo_lote"], user["ide"]))

                    if lot is None:
                        raise ValueError(
                            f"O lote {row['codigo_lote']} não existe "
                            "ou não pertence à tua empresa."
                        )

                    idl = lot["idl"]
                    order_key = (idl, order)

                    if order_key in seen_orders:
                        raise ValueError(
                            f"A ordem {order} está repetida neste CSV."
                        )

                    existing = self.fetchOne("""
                        SELECT ide
                        FROM EVENTO
                        WHERE idl = ?
                        AND ordem = ?
                    """, (idl, order))

                    if existing is not None:
                        raise ValueError(
                            f"A ordem {order} já existe neste lote."
                        )

                    seen_orders.add(order_key)

                    # Campos numéricos opcionais.
                    latitude = None
                    longitude = None
                    temperature = None

                    if row.get("latitude"):
                        try:
                            latitude = Decimal(
                                row["latitude"].replace(",", ".")
                            )
                        except InvalidOperation:
                            raise ValueError("Latitude inválida.")

                        if not Decimal("-90") <= latitude <= Decimal("90"):
                            raise ValueError("Latitude fora do intervalo permitido.")

                    if row.get("longitude"):
                        try:
                            longitude = Decimal(
                                row["longitude"].replace(",", ".")
                            )
                        except InvalidOperation:
                            raise ValueError("Longitude inválida.")

                        if not Decimal("-180") <= longitude <= Decimal("180"):
                            raise ValueError("Longitude fora do intervalo permitido.")

                    if row.get("temperatura"):
                        try:
                            temperature = Decimal(
                                row["temperatura"].replace(",", ".")
                            )
                        except InvalidOperation:
                            raise ValueError("Temperatura inválida.")

                    # Correções: a coluna ordem_corrigida identifica
                    # a ordem do evento a corrigir, não o seu ID.
                    corrected_event_id = None
                    correction_reason = row.get("motivo_correcao") or None
                    corrected_order = row.get("ordem_corrigida") or None

                    if event_type == "Correcao":
                        if not corrected_order:
                            raise ValueError(
                                "Uma correção exige a coluna ordem_corrigida."
                            )

                        if not correction_reason:
                            raise ValueError(
                                "Uma correção exige motivo_correcao."
                            )

                        try:
                            corrected_order = int(corrected_order)
                        except ValueError:
                            raise ValueError(
                                "ordem_corrigida tem de ser um número inteiro."
                            )

                        corrected = self.fetchOne("""
                            SELECT ide
                            FROM EVENTO
                            WHERE idl = ?
                            AND ordem = ?
                            AND idEmpresa = ?
                        """, (
                            idl,
                            corrected_order,
                            user["ide"]
                        ))

                        if corrected is None:
                            raise ValueError(
                                f"Não existe um evento da tua empresa "
                                f"com a ordem {corrected_order} neste lote."
                            )

                        corrected_event_id = corrected["ide"]

                    # Dados opcionais do documento.
                    document_type = row.get("documento_tipo") or None
                    document_reference = row.get("documento_ref") or None

                    if bool(document_type) != bool(document_reference):
                        raise ValueError(
                            "documento_tipo e documento_ref "
                            "têm de ser preenchidos em conjunto."
                        )

                    valid_rows.append({
                        "line": line,
                        "lot": row["codigo_lote"],
                        "idl": idl,
                        "order": order,
                        "type": event_type,
                        "date": event_date,
                        "gln": gln,
                        "location": location,
                        "latitude": latitude,
                        "longitude": longitude,
                        "temperature": temperature,
                        "observations": row.get("observacoes") or None,
                        "corrected_event_id": corrected_event_id,
                        "correction_reason": correction_reason,
                        "document_type": document_type,
                        "document_reference": document_reference
                    })

                except (ValueError, InvalidOperation) as exc:
                    errors.append((line, str(exc)))

        return valid_rows, errors


    def import_csv_rows(self, rows, user):
        """
        Importa as linhas previamente validadas.

        Cada linha é processada numa transação própria.
        Um erro numa linha não impede a importação das restantes.

        Devolve:
            (número_importado, erros)
        """
        imported = 0
        errors = []

        for data in rows:
            conn = get_connection()

            try:
                cursor = conn.cursor()

                # Voltar a confirmar que o lote pertence à empresa.
                cursor.execute("""
                    SELECT idl
                    FROM LOTE
                    WHERE codigo = ?
                    AND ide = ?
                """, (data["lot"], user["ide"]))

                lot = cursor.fetchone()

                if lot is None:
                    raise ValueError(
                        "O lote deixou de existir ou não pertence à tua empresa."
                    )

                idl = lot[0]

                # Impedir ordens duplicadas.
                cursor.execute("""
                    SELECT ide
                    FROM EVENTO
                    WHERE idl = ?
                    AND ordem = ?
                """, (idl, data["order"]))

                if cursor.fetchone() is not None:
                    raise ValueError(
                        f"A ordem {data['order']} já existe neste lote."
                    )

                # Confirmar novamente o GLN da empresa.
                cursor.execute("""
                    SELECT GLN
                    FROM EMPRESA
                    WHERE ide = ?
                """, (user["ide"],))

                company = cursor.fetchone()

                if company is None or str(company[0]).strip() != data["gln"]:
                    raise ValueError(
                        "O GLN do evento não corresponde à empresa autenticada."
                    )

                # Confirmar novamente o evento a corrigir.
                corrected_event_id = data["corrected_event_id"]

                if data["type"] == "Correcao":
                    cursor.execute("""
                        SELECT ide
                        FROM EVENTO
                        WHERE ide = ?
                        AND idl = ?
                        AND idEmpresa = ?
                    """, (
                        corrected_event_id,
                        idl,
                        user["ide"]
                    ))

                    if cursor.fetchone() is None:
                        raise ValueError(
                            "O evento a corrigir já não é válido."
                        )

                # Registar evento e bloco BookLedger através da procedure.
                cursor.execute("""
                    EXEC dbo.usp_RegistarEvento
                        @tipo = ?,
                        @dataHora = ?,
                        @localizacao = ?,
                        @latitude = ?,
                        @longitude = ?,
                        @temperatura = ?,
                        @observacoes = ?,
                        @ordem = ?,
                        @idEmpresa = ?,
                        @idl = ?,
                        @idu = ?,
                        @idEventocorrigido = ?,
                        @motivoCorrecao = ?,
                        @papel = NULL
                """, (
                    data["type"],
                    data["date"],
                    data["location"],
                    data["latitude"],
                    data["longitude"],
                    data["temperature"],
                    data["observations"],
                    data["order"],
                    user["ide"],
                    idl,
                    user["idu"],
                    corrected_event_id,
                    data["correction_reason"]
                ))

                # Procurar o SELECT devolvido pela procedure.
                while cursor.description is None:
                    if not cursor.nextset():
                        raise RuntimeError(
                            "A procedure não confirmou o registo do evento."
                        )

                result = cursor.fetchone()

                if result is None:
                    raise RuntimeError(
                        "A base de dados não confirmou o evento."
                    )

                event_id = result[0]

                # Associar documento, se existir.
                if data["document_type"] and data["document_reference"]:

                    cursor.execute("""
                        SELECT idd
                        FROM DOCUMENTO
                        WHERE tipo = ?
                        AND referencia = ?
                    """, (
                        data["document_type"],
                        data["document_reference"]
                    ))

                    document = cursor.fetchone()

                    if document is None:
                        cursor.execute("""
                            INSERT INTO DOCUMENTO (
                                tipo,
                                referencia,
                                dataEmissao,
                                entidadeEmissora,
                                hashFicheiro
                            )
                            OUTPUT INSERTED.idd
                            VALUES (?, ?, NULL, NULL, NULL)
                        """, (
                            data["document_type"],
                            data["document_reference"]
                        ))

                        document = cursor.fetchone()

                    document_id = document[0]

                    cursor.execute("""
                        IF NOT EXISTS (
                            SELECT 1
                            FROM EVENTO_DOCUMENTO
                            WHERE ide = ?
                            AND idd = ?
                        )
                        INSERT INTO EVENTO_DOCUMENTO (ide, idd)
                        VALUES (?, ?)
                    """, (
                        event_id,
                        document_id,
                        event_id,
                        document_id
                    ))

                conn.commit()
                imported += 1

            except Exception as exc:
                conn.rollback()
                errors.append((data["line"], str(exc)))

            finally:
                conn.close()

        return imported, errors