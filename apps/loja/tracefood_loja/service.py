"""Consultas e operações comerciais da loja no SQL Server."""

from contextlib import closing
from decimal import Decimal, InvalidOperation

from .database import connect


def positive_decimal(value, places, maximum, allow_zero=False):
    try:
        number = Decimal(str(value).strip().replace(",", "."))
        if not number.is_finite() or number < 0 or (not allow_zero and number == 0):
            raise ValueError
        if number > Decimal(maximum) or number != number.quantize(Decimal(1).scaleb(-places)):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError(f"Valor inválido. Usa até {places} casas decimais e um valor "
                         f"{'não negativo' if allow_zero else 'positivo'}.") from None
    return number


class LojaService:
    """Operações da loja. O contexto identifica a loja e o gestor da sessão."""

    def __init__(self, connection_factory=connect):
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
                        raise ValueError("O registo já não está disponível para esta operação.")
                conn.commit()
            except Exception:
                conn.rollback()
                raise

    def contexts(self):
        return self.query("""
            SELECT L.idl AS loja_id, L.codigoInterno AS codigo, L.cidade,
                   U.idu AS utilizador_id, U.username, U.notificacao
            FROM LOJA L JOIN UTILIZADOR U ON U.idl = L.idl
            WHERE U.perfil = 'GestorLoja'
            ORDER BY L.codigoInterno, U.username
        """)

    def lots(self):
        return self.query("""
            SELECT L.idl, L.codigo, P.nome, L.dataValidade, L.estado
            FROM LOTE L JOIN PRODUTO P ON P.idp = L.idp
            ORDER BY L.codigo
        """)

    def stock(self, store_id):
        """Calcula o stock por lote a partir das receções e vendas."""
        return self.query("""
            WITH R AS (
                SELECT idl, SUM(quantidade) AS recebido
                FROM RECECAO WHERE idLoja = ? GROUP BY idl
            ), V AS (
                SELECT idl, SUM(quantidade) AS vendido
                FROM VENDA WHERE idLoja = ? GROUP BY idl
            )
            SELECT L.idl, L.codigo, P.nome, P.unidadeVenda, L.dataValidade, L.estado,
                   R.recebido, COALESCE(V.vendido, 0) AS vendido,
                   R.recebido - COALESCE(V.vendido, 0) AS disponivel
            FROM R JOIN LOTE L ON L.idl = R.idl
            JOIN PRODUTO P ON P.idp = L.idp
            LEFT JOIN V ON V.idl = R.idl
            ORDER BY L.dataValidade, L.codigo
        """, (store_id, store_id))

    def receive(self, lot_id, store_id, quantity):
        """Regista uma entrada de stock na loja."""
        quantity = positive_decimal(quantity, 3, "999999999.999")
        self.write("""
            INSERT INTO RECECAO (data_hora, quantidade, idl, idLoja)
            VALUES (SYSDATETIME(), ?, ?, ?)
        """, (quantity, lot_id, store_id))

    def sell(self, lot_id, store_id, user_id, quantity, price):
        """Regista a venda pela procedure da base de dados."""
        quantity = positive_decimal(quantity, 3, "999999999.999")
        price = positive_decimal(price, 2, "99999999.99", allow_zero=True)
        self.write("""
            EXEC dbo.usp_RegistarVenda @idl = ?, @idLoja = ?,
                @quantidade = ?, @preco_unitario = ?, @idu = ?
        """, (lot_id, store_id, quantity, price, user_id))

    def sales(self, store_id):
        """Obtém o histórico de vendas da loja."""
        return self.query("""
            SELECT V.idv, V.data_hora, L.codigo, P.nome, V.quantidade, V.preco_unitario,
                   V.quantidade * V.preco_unitario AS total
            FROM VENDA V JOIN LOTE L ON L.idl = V.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE V.idLoja = ? ORDER BY V.data_hora DESC, V.idv DESC
        """, (store_id,))

    def receipts(self, store_id):
        """Lista cada receção, incluindo a data e a quantidade."""
        return self.query("""
            SELECT R.idr, R.data_hora, L.codigo, P.nome, R.quantidade, P.unidadeVenda
            FROM RECECAO R JOIN LOTE L ON L.idl = R.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE R.idLoja = ? ORDER BY R.data_hora DESC, R.idr DESC
        """, (store_id,))

    def alerts(self, store_id):
        """Consulta os alertas relevantes para os lotes recebidos."""
        return self.query("""
            SELECT A.ida, L.codigo, A.data_hora, A.prioridade, A.gravidade,
                   A.motivo, A.estado
            FROM ALERTA A JOIN LOTE L ON L.idl = A.idl
            WHERE EXISTS (SELECT 1 FROM RECECAO R
                          WHERE R.idl = A.idl AND R.idLoja = ?)
              AND (A.prioridade = 'Alta' OR A.motivo LIKE '%validade%'
                   OR A.motivo LIKE '%recolh%')
            ORDER BY A.data_hora DESC
        """, (store_id,))

    def resolve_alert(self, alert_id, store_id, user_id):
        """Marca um alerta ativo como resolvido."""
        self.write("""
            UPDATE A SET estado = 'Resolvido', data_hora_resolucao = SYSDATETIME(),
                         iduResolucao = ?
            FROM ALERTA A
            WHERE A.ida = ? AND A.estado = 'Ativo'
              AND EXISTS (SELECT 1 FROM RECECAO R
                          WHERE R.idl = A.idl AND R.idLoja = ?)
        """, (user_id, alert_id, store_id), require_row=True)

    def set_notifications(self, user_id, enabled):
        self.write("UPDATE UTILIZADOR SET notificacao = ? WHERE idu = ?",
                   (bool(enabled), user_id), require_row=True)

    def statistics(self, store_id):
        return self.query("""
            SELECT
              (SELECT COUNT(DISTINCT idl) FROM RECECAO WHERE idLoja = ?) AS lotes,
              (SELECT COUNT(*) FROM VENDA WHERE idLoja = ?) AS vendas,
              (SELECT COALESCE(SUM(quantidade * preco_unitario), 0)
               FROM VENDA WHERE idLoja = ?) AS receita,
              (SELECT COUNT(*) FROM ALERTA A WHERE A.estado = 'Ativo'
               AND A.gravidade >= 3 AND EXISTS
               (SELECT 1 FROM RECECAO R WHERE R.idl = A.idl AND R.idLoja = ?)) AS alertas_graves,
              (SELECT COUNT(*) FROM ALERTA WHERE estado = 'Ativo' AND gravidade >= 3) AS global_graves
        """, (store_id, store_id, store_id, store_id))[0]
