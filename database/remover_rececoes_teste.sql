-- Remove exclusivamente as receções identificadas pelo script de teste.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF OBJECT_ID('dbo.TEMP_RECECOES_TESTE', 'U') IS NULL
    THROW 50001, 'Tabela de controlo inexistente.', 1;
DELETE R FROM dbo.RECECAO R
JOIN dbo.TEMP_RECECOES_TESTE T ON T.idr = R.idr;
DROP TABLE dbo.TEMP_RECECOES_TESTE;
COMMIT;
