
from decimal import Decimal
from datetime import datetime

from tracefood.repositories.database import get_connection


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
