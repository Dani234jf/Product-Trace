"""Consultas de rastreabilidade e estatísticas no SQL Server."""

from contextlib import closing


def connect():
    import pyodbc

    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost\\SQLEXPRESS;DATABASE=ProductTrace;Trusted_Connection=yes;"
        "TrustServerCertificate=yes;",
        timeout=8,
    )


class SqlRepository:
    def __init__(self, connection_factory=connect):
        self.connection_factory = connection_factory

    def query(self, sql, params=()):
        with closing(self.connection_factory()) as conn:
            with closing(conn.cursor()) as cursor:
                cursor.execute(sql, params)
                columns = [column[0] for column in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def search(self, term):
        """Pesquisa lotes pelo código ou pelo EAN do produto."""
        term = term.strip()
        if not term:
            return []
        return self.query("""
            SELECT TOP (100) L.idl, L.codigo, P.EAN, P.nome, L.dataProducao,
                   L.dataValidade, L.paisOrigem, L.estado
            FROM LOTE L JOIN PRODUTO P ON P.idp = L.idp
            WHERE CHARINDEX(?, L.codigo) > 0 OR CONVERT(varchar(20), P.EAN) = ?
            ORDER BY L.codigo
        """, (term, term))

    def lot(self, lot_id):
        rows = self.query("""
            SELECT L.idl, L.codigo, P.EAN, P.nome, P.categoria, P.descricao,
                   P.unidadeVenda, P.conservacao, P.tempMin, P.tempMax,
                   L.dataProducao, L.dataValidade, L.paisOrigem, L.estado,
                   E.nome AS empresa
            FROM LOTE L JOIN PRODUTO P ON P.idp = L.idp
            JOIN EMPRESA E ON E.ide = L.ide WHERE L.idl = ?
        """, (lot_id,))
        return rows[0] if rows else None

    def timeline(self, lot_id):
        """Ordena os acontecimentos do lote cronologicamente."""
        return self.query("""
            SELECT E.ide, E.ordem, E.tipo, E.dataHora, E.localizacao,
                   E.temperatura, F.nome AS empresa, F.tipo AS papel,
                   E.observacoes, E.idEventocorrigido, E.motivoCorrecao
            FROM EVENTO E JOIN EMPRESA F ON F.ide = E.idEmpresa
            WHERE E.idl = ? ORDER BY E.dataHora, E.ordem
        """, (lot_id,))

    def documents(self, lot_id):
        return self.query("""
            SELECT E.ordem, D.tipo, D.referencia, D.dataEmissao, D.entidadeEmissora
            FROM EVENTO E JOIN EVENTO_DOCUMENTO ED ON ED.ide = E.ide
            JOIN DOCUMENTO D ON D.idd = ED.idd
            WHERE E.idl = ? ORDER BY E.ordem, D.tipo
        """, (lot_id,))

    def certificates(self, lot_id):
        """Lista as certificações das empresas associadas ao lote."""
        return self.query("""
            SELECT F.nome AS empresa, C.nome, C.organismoEmissor, C.numero, C.dataValidade
            FROM CERTIFICADO C JOIN EMPRESA F ON F.ide = C.ide
            WHERE F.ide IN (
                SELECT ide FROM LOTE WHERE idl = ?
                UNION SELECT idEmpresa FROM EVENTO WHERE idl = ?
            ) ORDER BY F.nome, C.nome
        """, (lot_id, lot_id))

    def statistics(self):
        """Calcula os indicadores globais apresentados no painel."""
        summary = self.query("""
            SELECT
              (SELECT COUNT(*) FROM LOTE) AS lotes,
              (SELECT COUNT(*) FROM ALERTA WHERE estado = 'Ativo' AND gravidade >= 3) AS graves,
              (SELECT COUNT(*) FROM LOTE WHERE dataValidade >= CAST(GETDATE() AS date)
               AND dataValidade < DATEADD(day, 7, CAST(GETDATE() AS date))) AS validade,
              (SELECT COUNT(*) FROM LOTE L CROSS APPLY (
                  SELECT TOP (1) tipo, dataHora FROM EVENTO
                  WHERE idl = L.idl ORDER BY dataHora DESC, ordem DESC
               ) E WHERE E.tipo = 'Transporte' AND E.dataHora < DATEADD(hour, -48, SYSDATETIME()))
               AS transporte
        """)[0]
        suppliers = self.query("""
            SELECT F.nome AS empresa, L.paisOrigem AS pais, COUNT(*) AS lotes
            FROM LOTE L JOIN EMPRESA F ON F.ide = L.ide
            WHERE L.dataProducao >= DATEADD(month, -1, CAST(GETDATE() AS date))
              AND L.dataProducao <= CAST(GETDATE() AS date)
            GROUP BY F.nome, L.paisOrigem ORDER BY COUNT(*) DESC, F.nome
        """)
        temperatures = self.query("""
            SELECT YEAR(E.dataHora) AS ano, MONTH(E.dataHora) AS mes, COUNT(*) AS total
            FROM EVENTO E JOIN LOTE L ON L.idl = E.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE E.temperatura IS NOT NULL
              AND (E.temperatura < P.tempMin OR E.temperatura > P.tempMax)
            GROUP BY YEAR(E.dataHora), MONTH(E.dataHora)
            ORDER BY ano, mes
        """)
        return summary, suppliers, temperatures

    def store_sales(self):
        """Resume vendas e receita por loja, incluindo lojas sem vendas."""
        return self.query("""
            SELECT L.codigoInterno AS codigo, L.cidade,
                   COUNT(V.idv) AS vendas,
                   COALESCE(SUM(V.quantidade * V.preco_unitario), 0) AS receita
            FROM LOJA L LEFT JOIN VENDA V ON V.idLoja = L.idl
            GROUP BY L.idl, L.codigoInterno, L.cidade
            ORDER BY L.codigoInterno
        """)
