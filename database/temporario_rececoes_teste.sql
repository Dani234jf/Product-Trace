-- Executar em TP. Guarda os IDs das receções criadas para remoção posterior.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF OBJECT_ID('dbo.TEMP_RECECOES_TESTE', 'U') IS NOT NULL
    THROW 50001, 'A tabela de controlo já existe.', 1;
CREATE TABLE dbo.TEMP_RECECOES_TESTE (idr int NOT NULL PRIMARY KEY);

INSERT INTO dbo.RECECAO (data_hora, quantidade, idl, idLoja)
OUTPUT INSERTED.idr INTO dbo.TEMP_RECECOES_TESTE (idr)
SELECT MIN(V.data_hora), SUM(V.quantidade) + 10, V.idl, V.idLoja
FROM dbo.VENDA V
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.RECECAO R WHERE R.idl = V.idl AND R.idLoja = V.idLoja
)
GROUP BY V.idl, V.idLoja
HAVING SUM(V.quantidade) + 10 <= 999999999.999;

COMMIT;
SELECT COUNT(*) AS rececoes_criadas FROM dbo.TEMP_RECECOES_TESTE;
