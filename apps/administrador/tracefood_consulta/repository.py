from contextlib import closing

from apps.common.database import get_connection


class SqlRepository:
    def __init__(self, user, connection_factory=get_connection):
        self.connection_factory = connection_factory

        try:
            self.user_id = int(user["idu"])
        except (KeyError, TypeError, ValueError):
            raise PermissionError("Sessão de utilizador inválida.") from None

        if self.user_id <= 0:
            raise PermissionError("Sessão de utilizador inválida.")

        self.profile = self._current_user()["perfil"]

    def query(self, sql, params=()):
        with closing(self.connection_factory()) as conn:
            with closing(conn.cursor()) as cursor:
                cursor.execute(sql, params)

                if cursor.description is None:
                    return []

                columns = [column[0] for column in cursor.description]
                return [
                    dict(zip(columns, row))
                    for row in cursor.fetchall()
                ]

    def _current_user(self):
        rows = self.query("""
            SELECT idu, perfil, ide, idl
            FROM UTILIZADOR
            WHERE idu = ?
        """, (self.user_id,))

        if not rows:
            raise PermissionError(
                "Utilizador inexistente ou sessão inválida."
            )

        return rows[0]

    def _scope(self, alias="L"):
        """Devolve a condição SQL de acesso aos lotes."""
        condition = f"""
            EXISTS (
                SELECT 1
                FROM UTILIZADOR U
                WHERE U.idu = ?
                  AND (
                      U.perfil IN ('Administrador', 'Consumidor')

                      OR (
                          U.perfil = 'OperadorFornecedor'
                          AND U.ide = {alias}.ide
                      )

                      OR (
                          U.perfil = 'GestorLoja'
                          AND EXISTS (
                              SELECT 1
                              FROM RECECAO R
                              WHERE R.idl = {alias}.idl
                                AND R.idLoja = U.idl
                          )
                      )
                  )
            )
        """

        return condition, (self.user_id,)

    def search(self, term):
        """Pesquisa lotes acessíveis pelo código ou EAN."""
        term = term.strip()

        if not term:
            return []

        scope, params = self._scope()

        return self.query(f"""
            SELECT TOP (100)
                L.idl, L.codigo, P.EAN, P.nome,
                L.dataProducao, L.dataValidade,
                L.paisOrigem, L.estado
            FROM LOTE L
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE (
                CHARINDEX(?, L.codigo) > 0
                OR CONVERT(varchar(20), P.EAN) = ?
            )
            AND {scope}
            ORDER BY L.codigo
        """, (term, term, *params))

    def lot(self, lot_id):
        """Obtém os dados de um lote acessível."""
        scope, params = self._scope()

        rows = self.query(f"""
            SELECT
                L.idl, L.codigo, P.EAN, P.nome,
                P.categoria, P.descricao, P.unidadeVenda,
                P.conservacao, P.tempMin, P.tempMax,
                L.dataProducao, L.dataValidade,
                L.paisOrigem, L.estado,
                E.nome AS empresa
            FROM LOTE L
            JOIN PRODUTO P ON P.idp = L.idp
            JOIN EMPRESA E ON E.ide = L.ide
            WHERE L.idl = ?
              AND {scope}
        """, (lot_id, *params))

        return rows[0] if rows else None

    def timeline(self, lot_id):
        """Consulta os eventos de um lote acessível."""
        scope, params = self._scope()

        return self.query(f"""
            SELECT
                E.ide, E.ordem, E.tipo, E.dataHora,
                E.localizacao, E.temperatura,
                F.nome AS empresa, E.papel,
                E.observacoes, E.idEventocorrigido,
                E.motivoCorrecao
            FROM EVENTO E
            JOIN EMPRESA F ON F.ide = E.idEmpresa
            WHERE E.idl = ?
              AND EXISTS (
                  SELECT 1
                  FROM LOTE L
                  WHERE L.idl = E.idl
                    AND {scope}
              )
            ORDER BY E.dataHora, E.ordem
        """, (lot_id, *params))

    def documents(self, lot_id):
        """Consulta documentos associados a um lote acessível."""
        scope, params = self._scope()

        return self.query(f"""
            SELECT
                E.ordem, D.tipo, D.referencia,
                D.dataEmissao, D.entidadeEmissora
            FROM EVENTO E
            JOIN EVENTO_DOCUMENTO ED ON ED.ide = E.ide
            JOIN DOCUMENTO D ON D.idd = ED.idd
            JOIN LOTE L ON L.idl = E.idl
            WHERE L.idl = ?
              AND {scope}
            ORDER BY E.ordem, D.tipo
        """, (lot_id, *params))

    def certificates(self, lot_id):
        """Consulta certificações das empresas associadas ao lote."""
        scope, params = self._scope()

        return self.query(f"""
            SELECT DISTINCT
                F.nome AS empresa, C.nome,
                C.organismoEmissor, C.numero, C.dataValidade
            FROM CERTIFICADO C
            JOIN EMPRESA F ON F.ide = C.ide
            WHERE EXISTS (
                SELECT 1
                FROM LOTE L
                WHERE L.idl = ?
                  AND {scope}
                  AND (
                      L.ide = C.ide
                      OR EXISTS (
                          SELECT 1
                          FROM EVENTO E
                          WHERE E.idl = L.idl
                            AND E.idEmpresa = C.ide
                      )
                  )
            )
            ORDER BY F.nome, C.nome
        """, (lot_id, *params))

    def statistics(self):
        """Calcula estatísticas dos lotes acessíveis."""
        profile = self._current_user()["perfil"]

        if profile == "Consumidor":
            raise PermissionError(
                "O consumidor não tem acesso às estatísticas."
            )

        scope, params = self._scope()

        summary = self.query(f"""
            WITH LotesVisiveis AS (
                SELECT L.*
                FROM LOTE L
                WHERE {scope}
            )
            SELECT
                (SELECT COUNT(*)
                 FROM LotesVisiveis) AS lotes,

                (SELECT COUNT(*)
                 FROM ALERTA A
                 JOIN LotesVisiveis L ON L.idl = A.idl
                 WHERE A.estado = 'Ativo'
                   AND A.gravidade >= 3) AS graves,

                (SELECT COUNT(*)
                 FROM LotesVisiveis
                 WHERE dataValidade >= CAST(GETDATE() AS date)
                   AND dataValidade < DATEADD(
                       day, 7, CAST(GETDATE() AS date)
                   )) AS validade,

                (SELECT COUNT(*)
                 FROM LotesVisiveis L
                 CROSS APPLY (
                     SELECT TOP (1) tipo, dataHora
                     FROM EVENTO
                     WHERE idl = L.idl
                     ORDER BY dataHora DESC, ordem DESC
                 ) E
                 WHERE E.tipo = 'Transporte'
                   AND E.dataHora < DATEADD(
                       hour, -48, SYSDATETIME()
                   )) AS transporte
        """, params)[0]

        suppliers = self.query(f"""
            SELECT
                F.nome AS empresa,
                L.paisOrigem AS pais,
                COUNT(*) AS lotes
            FROM LOTE L
            JOIN EMPRESA F ON F.ide = L.ide
            WHERE L.dataProducao >= DATEADD(
                month, -1, CAST(GETDATE() AS date)
            )
              AND L.dataProducao <= CAST(GETDATE() AS date)
              AND {scope}
            GROUP BY F.nome, L.paisOrigem
            ORDER BY COUNT(*) DESC, F.nome
        """, params)

        temperatures = self.query(f"""
            SELECT
                YEAR(E.dataHora) AS ano,
                MONTH(E.dataHora) AS mes,
                COUNT(*) AS total
            FROM EVENTO E
            JOIN LOTE L ON L.idl = E.idl
            JOIN PRODUTO P ON P.idp = L.idp
            WHERE E.temperatura IS NOT NULL
              AND (
                  E.temperatura < P.tempMin
                  OR E.temperatura > P.tempMax
              )
              AND {scope}
            GROUP BY YEAR(E.dataHora), MONTH(E.dataHora)
            ORDER BY ano, mes
        """, params)

        return summary, suppliers, temperatures

    def store_sales(self):
        """Consulta vendas apenas nas lojas autorizadas."""
        profile = self._current_user()["perfil"]

        if profile == "Consumidor":
            raise PermissionError(
                "O consumidor não tem acesso às vendas."
            )

        if profile == "OperadorFornecedor":
            return []

        if profile == "GestorLoja":
            return self.query("""
                SELECT
                    L.codigoInterno AS codigo,
                    L.cidade,
                    COUNT(V.idv) AS vendas,
                    COALESCE(
                        SUM(V.quantidade * V.preco_unitario), 0
                    ) AS receita
                FROM LOJA L
                LEFT JOIN VENDA V ON V.idLoja = L.idl
                WHERE EXISTS (
                    SELECT 1
                    FROM UTILIZADOR U
                    WHERE U.idu = ?
                      AND U.perfil = 'GestorLoja'
                      AND U.idl = L.idl
                )
                GROUP BY L.idl, L.codigoInterno, L.cidade
            """, (self.user_id,))

        if profile == "Administrador":
            return self.query("""
                SELECT
                    L.codigoInterno AS codigo,
                    L.cidade,
                    COUNT(V.idv) AS vendas,
                    COALESCE(
                        SUM(V.quantidade * V.preco_unitario), 0
                    ) AS receita
                FROM LOJA L
                LEFT JOIN VENDA V ON V.idLoja = L.idl
                GROUP BY L.idl, L.codigoInterno, L.cidade
                ORDER BY L.codigoInterno
            """)

        raise PermissionError(
            "Perfil sem autorização para consultar vendas."
        )

	    # =========================
    # ADMINISTRAÇÃO
    # =========================

    def _require_admin(self):
        """Garante que apenas administradores acedem a estas operações."""
        if self._current_user()["perfil"] != "Administrador":
            raise PermissionError(
                "Apenas um administrador pode aceder a esta funcionalidade."
            )

    def admin_overview(self):
        """Obtém indicadores gerais da base de dados."""
        self._require_admin()

        rows = self.query("""
            SELECT
                (SELECT COUNT(*) FROM UTILIZADOR) AS utilizadores,
                (SELECT COUNT(*) FROM EMPRESA) AS empresas,
                (SELECT COUNT(*) FROM LOJA) AS lojas,
                (SELECT COUNT(*) FROM LOTE) AS lotes,
                (SELECT COUNT(*) FROM EVENTO) AS eventos,
                (SELECT COUNT(*) FROM BOOKLEDGER) AS blocos,
                (SELECT COUNT(*) FROM AUDITORIA
                 WHERE resultado = 'Invalida') AS invalidacoes
        """)

        return rows[0]

    def admin_users(self):
        """Lista utilizadores sem expor as respetivas palavras-passe."""
        self._require_admin()

        return self.query("""
            SELECT
                U.idu,
                U.username,
                U.perfil,
                U.notificacao,
                E.nome AS empresa,
                L.codigoInterno AS loja
            FROM UTILIZADOR U
            LEFT JOIN EMPRESA E ON E.ide = U.ide
            LEFT JOIN LOJA L ON L.idl = U.idl
            ORDER BY U.idu
        """)

    def admin_lots(self):
        """Lista os lotes disponíveis para validação."""
        self._require_admin()

        return self.query("""
            SELECT idl, codigo, estado
            FROM LOTE
            ORDER BY codigo
        """)

    def validate_lot(self, lot_id):
        """Executa a validação real do BookLedger para um lote."""
        self._require_admin()

        lot_id = int(lot_id)
        if lot_id <= 0:
            raise ValueError("Identificador de lote inválido.")

        rows = self.query("""
            EXEC dbo.usp_ValidarCadeiaLote ?, ?
        """, (lot_id, self.user_id))

        if not rows:
            raise RuntimeError(
                "A validação não devolveu qualquer resultado."
            )

        return rows[0]

    def validate_all_lots(self):
        """Valida todos os lotes e regista os resultados na auditoria."""
        self._require_admin()

        lots = self.admin_lots()
        results = []

        for lot in lots:
            result = self.validate_lot(lot["idl"])
            results.append({
                "codigo": lot["codigo"],
                "resultado": result["resultado"],
                "descricao": result["descricao"]
            })

        return results

    def admin_audit_logs(self):
        """Consulta o histórico de validações."""
        self._require_admin()

        return self.query("""
            SELECT TOP (200)
                A.ida,
                A.data_hora,
                A.resultado,
                A.descricao,
                U.username,
                L.codigo,
                A.idb
            FROM AUDITORIA A
            JOIN UTILIZADOR U ON U.idu = A.idu
            JOIN LOTE L ON L.idl = A.idl
            ORDER BY A.data_hora DESC, A.ida DESC
        """)