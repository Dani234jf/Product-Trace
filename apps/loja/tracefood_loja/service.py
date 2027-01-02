from contextlib import closing
from decimal import Decimal, InvalidOperation

from apps.common.database import get_connection


def positive_decimal(value, places, maximum, allow_zero=False):
    try:
        number = Decimal(str(value).strip().replace(",", "."))
        if not number.is_finite() or number < 0 or (not allow_zero and number == 0):
            raise ValueError
        if number > Decimal(maximum) or number != number.quantize(Decimal(1).scaleb(-places)):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError(f"Valor inválido. Usa até {places} casas decimais.") from None
    return number


class LojaService:
    def __init__(self, connection_factory=get_connection):
        self.connection_factory = connection_factory

    def query(self, sql, params=()):
        with closing(self.connection_factory()) as conn:
            with closing(conn.cursor()) as cursor:
                cursor.execute(sql, params)
                columns = [column[0] for column in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def write(self, sql, params=(), require_row=False):
        with closing(self.connection_factory()) as conn:
            try:
                with closing(conn.cursor()) as cursor:
                    cursor.execute(sql, params)
                    if require_row and cursor.rowcount == 0:
                        raise ValueError("Registo indisponível ou sem permissões.")
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def contexts(self, user_id):
        return self.query("""
            SELECT L.idl AS loja_id, L.codigoInterno AS codigo, L.cidade,
                   U.idu AS utilizador_id, U.username, U.notificacao
            FROM UTILIZADOR U
            INNER JOIN LOJA L ON L.idl = U.idl
            WHERE U.idu = ? AND U.perfil = 'GestorLoja'
        """, (user_id,))

    def _validate_manager(self, user_id, store_id):
        result = self.query("""
            SELECT 1 AS autorizado
            FROM UTILIZADOR
            WHERE idu = ? AND idl = ? AND perfil = 'GestorLoja'
        """, (user_id, store_id))

        if not result:
            raise PermissionError("Não tens permissões para esta loja.")

    def lots(self, store_id):
        return self.query("""
            SELECT DISTINCT L.idl, L.codigo, P.nome, L.dataValidade, L.estado
            FROM LOTE L
            JOIN PRODUTO P ON P.idp = L.idp
            JOIN RECECAO R ON R.idl = L.idl
            WHERE R.idLoja = ?
            ORDER BY L.codigo
        """, (store_id,))

    def stock(self, store_id):
        return self.query("""
            WITH R AS (
                SELECT idl, SUM(quantidade) AS recebido
                FROM RECECAO WHERE idLoja = ? GROUP BY idl
            ), V AS (
                SELECT idl, SUM(quantidade) AS vendido
                FROM VENDA WHERE idLoja = ? GROUP BY idl
            )
            SELECT L.idl, L.codigo, P.nome, P.unidadeVenda,
                   L.dataValidade, L.estado, R.recebido,
                   COALESCE(V.vendido, 0) AS vendido,
                   R.recebido - COALESCE(V.vendido, 0) AS disponivel
            FROM R
            JOIN LOTE L ON L.idl = R.idl
            JOIN PRODUTO P ON P.idp = L.idp
            LEFT JOIN V ON V.idl = R.idl
            ORDER BY L.dataValidade, L.codigo
        """, (store_id, store_id))

    def receive(self, lot_id, store_id, quantity, user_id):
        quantity = positive_decimal(quantity, 3, "999999999.999")
        self._validate_manager(user_id, store_id)

        lot = self.query("""
            SELECT 1 AS valido
            FROM LOTE
            WHERE idl = ?
        """, (lot_id,))

        if not lot:
            raise ValueError("Lote inexistente.")

        self.write("""
            INSERT INTO RECECAO (data_hora, quantidade, idl, idLoja)
            VALUES (SYSDATETIME(), ?, ?, ?)
        """, (quantity, lot_id, store_id))

    def sell(self, lot_id, store_id, user_id, quantity, price):
        quantity = positive_decimal(quantity, 3, "999999999.999")
        price = positive_decimal(price, 2, "99999999.99", allow_zero=True)
        self._validate_manager(user_id, store_id)

        self.write("""
            EXEC dbo.usp_RegistarVenda
                @idl = ?, @idLoja = ?,
                @quantidade = ?, @preco_unitario = ?, @idu = ?
        """, (lot_id, store_id, quantity, price, user_id))

    def sales(self, store_id):
        return self.query("""
            SELECT V.idv, V.data_hora, L.codigo, P.nome,
                   V.quantidade, V.preco_unitario,
                   V.quantidade * V.preco_unitario AS total
            FROM VENDA V
            JOIN LOTE L ON L.idl = V.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE V.idLoja = ?
            ORDER BY V.data_hora DESC, V.idv DESC
        """, (store_id,))

    def receipts(self, store_id):
        return self.query("""
            SELECT R.idr, R.data_hora, L.codigo, P.nome,
                   R.quantidade, P.unidadeVenda
            FROM RECECAO R
            JOIN LOTE L ON L.idl = R.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE R.idLoja = ?
            ORDER BY R.data_hora DESC, R.idr DESC
        """, (store_id,))

    def alerts(self, store_id):
        return self.query("""
            SELECT DISTINCT A.ida, L.codigo, A.data_hora,
                   A.prioridade, A.gravidade, A.motivo, A.estado
            FROM ALERTA A
            JOIN LOTE L ON L.idl = A.idl
            JOIN RECECAO R ON R.idl = L.idl
            WHERE R.idLoja = ?
              AND (A.prioridade = 'Alta'
                   OR A.motivo LIKE '%validade%'
                   OR A.motivo LIKE '%recolh%')
            ORDER BY A.data_hora DESC
        """, (store_id,))

    def resolve_alert(self, alert_id, store_id, user_id):
        self._validate_manager(user_id, store_id)

        self.write("""
            UPDATE A
            SET estado = 'Resolvido',
                data_hora_resolucao = SYSDATETIME(),
                iduResolucao = ?
            FROM ALERTA A
            WHERE A.ida = ?
              AND A.estado = 'Ativo'
              AND EXISTS (
                  SELECT 1
                  FROM RECECAO R
                  WHERE R.idl = A.idl AND R.idLoja = ?
              )
        """, (user_id, alert_id, store_id), require_row=True)

    def set_notifications(self, user_id, enabled):
        self.write("""
            UPDATE UTILIZADOR
            SET notificacao = ?
            WHERE idu = ? AND perfil = 'GestorLoja'
        """, (bool(enabled), user_id), require_row=True)

    def statistics(self, store_id):
        return self.query("""
            SELECT
              (SELECT COUNT(DISTINCT idl)
               FROM RECECAO WHERE idLoja = ?) AS lotes,
              (SELECT COUNT(*)
               FROM VENDA WHERE idLoja = ?) AS vendas,
              (SELECT COALESCE(SUM(quantidade * preco_unitario), 0)
               FROM VENDA WHERE idLoja = ?) AS receita,
              (SELECT COUNT(DISTINCT A.ida)
               FROM ALERTA A
               WHERE A.estado = 'Ativo' AND A.gravidade >= 3
                 AND EXISTS (
                     SELECT 1 FROM RECECAO R
                     WHERE R.idl = A.idl AND R.idLoja = ?
                 )) AS alertas_graves,
              (SELECT COUNT(DISTINCT A.ida)
               FROM ALERTA A
               WHERE A.estado = 'Ativo' AND A.gravidade >= 3
                 AND EXISTS (
                     SELECT 1 FROM RECECAO R
                     WHERE R.idl = A.idl AND R.idLoja = ?
                 )) AS global_graves
        """, (store_id, store_id, store_id, store_id, store_id))[0]
