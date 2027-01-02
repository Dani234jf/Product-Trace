
USE ProductTrace;
GO

SET NOCOUNT ON;
GO

PRINT '======================================';
PRINT ' ProductTrace - Reset FORCADO';
PRINT '======================================';

BEGIN TRY

    BEGIN TRANSACTION;

    -- 1. Desativar triggers de todas as tabelas
    DISABLE TRIGGER ALL ON DATABASE;

    -- Desativar explicitamente triggers das tabelas
    DECLARE @sql NVARCHAR(MAX) = N'';

    SELECT @sql +=
        N'DISABLE TRIGGER ALL ON '
        + QUOTENAME(SCHEMA_NAME(schema_id))
        + N'.' + QUOTENAME(name) + N';'
    FROM sys.tables;

    EXEC sp_executesql @sql;

    PRINT 'Triggers desativados.';

    -- 2. Eliminar dados
    DELETE FROM AUDITORIA;
    DELETE FROM ALERTA;
    DELETE FROM BOOKLEDGER;
    DELETE FROM EVENTO_DOCUMENTO;
    DELETE FROM DOCUMENTO;
    DELETE FROM EVENTO;
    DELETE FROM VENDA;
    DELETE FROM RECECAO;
    DELETE FROM CERTIFICADO;
    DELETE FROM UTILIZADOR;
    DELETE FROM LOTE;
    DELETE FROM LOJA;
    DELETE FROM EMPRESA;
    DELETE FROM PRODUTO;

    PRINT 'Todos os dados eliminados.';

    -- 3. Reiniciar IDENTITY
    DBCC CHECKIDENT ('AUDITORIA', RESEED, 0);
    DBCC CHECKIDENT ('ALERTA', RESEED, 0);
    DBCC CHECKIDENT ('BOOKLEDGER', RESEED, 0);
    DBCC CHECKIDENT ('DOCUMENTO', RESEED, 0);
    DBCC CHECKIDENT ('EVENTO', RESEED, 0);
    DBCC CHECKIDENT ('VENDA', RESEED, 0);
    DBCC CHECKIDENT ('RECECAO', RESEED, 0);
    DBCC CHECKIDENT ('CERTIFICADO', RESEED, 0);
    DBCC CHECKIDENT ('UTILIZADOR', RESEED, 0);
    DBCC CHECKIDENT ('LOTE', RESEED, 0);
    DBCC CHECKIDENT ('LOJA', RESEED, 0);
    DBCC CHECKIDENT ('EMPRESA', RESEED, 0);
    DBCC CHECKIDENT ('PRODUTO', RESEED, 0);

    -- 4. Reativar triggers das tabelas
    SET @sql = N'';

    SELECT @sql +=
        N'ENABLE TRIGGER ALL ON '
        + QUOTENAME(SCHEMA_NAME(schema_id))
        + N'.' + QUOTENAME(name) + N';'
    FROM sys.tables;

    EXEC sp_executesql @sql;

    -- Reativar triggers de base de dados
    ENABLE TRIGGER ALL ON DATABASE;

    COMMIT TRANSACTION;

    PRINT 'Triggers reativados.';
    PRINT '======================================';
    PRINT ' RESET CONCLUIDO COM SUCESSO!';
    PRINT '======================================';

END TRY
BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    -- Garantir que os triggers ficam ativos
    DECLARE @restore NVARCHAR(MAX) = N'';

    SELECT @restore +=
        N'ENABLE TRIGGER ALL ON '
        + QUOTENAME(SCHEMA_NAME(schema_id))
        + N'.' + QUOTENAME(name) + N';'
    FROM sys.tables;

    EXEC sp_executesql @restore;

    ENABLE TRIGGER ALL ON DATABASE;

    PRINT 'ERRO NO RESET:';
    PRINT ERROR_MESSAGE();

    THROW;

END CATCH;
GO
