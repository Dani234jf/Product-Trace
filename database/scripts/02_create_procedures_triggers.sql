
/* =========================
   2. PROCEDURES
   ========================= */


CREATE PROCEDURE dbo.usp_CriarLote
    @codigo VARCHAR(50),
    @EAN BIGINT,
    @dataProducao DATE,
    @dataValidade DATE,
    @quantInicial DECIMAL(12,3),
    @paisOrigem NVARCHAR(50),
    @idu INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @ide INT;
    DECLARE @idp INT;
    DECLARE @idl INT;

    -- Identificar a empresa do utilizador autenticado.
    SELECT @ide = ide
    FROM UTILIZADOR
    WHERE idu = @idu
      AND perfil = 'OperadorFornecedor'
      AND ide IS NOT NULL;

    IF @ide IS NULL
        THROW 50001, 'O utilizador nao tem permissao para criar lotes.', 1;

    -- Verificar se o produto existe.
    SELECT @idp = idp
    FROM PRODUTO
    WHERE EAN = @EAN;

    IF @idp IS NULL
        THROW 50002, 'Nao existe nenhum produto com esse EAN.', 1;

    -- Validar os dados.
    IF @dataValidade < @dataProducao
        THROW 50003, 'A data de validade nao pode ser anterior a data de producao.', 1;

    IF @quantInicial <= 0
        THROW 50004, 'A quantidade tem de ser superior a zero.', 1;

    IF EXISTS (SELECT 1 FROM LOTE WHERE codigo = @codigo)
        THROW 50005, 'Ja existe um lote com esse codigo.', 1;

    -- Criar o lote.
    INSERT INTO LOTE
    (
        codigo,
        dataValidade,
        dataProducao,
        quantInicial,
        paisOrigem,
        idp,
        ide
    )
    VALUES
    (
        @codigo,
        @dataValidade,
        @dataProducao,
        @quantInicial,
        @paisOrigem,
        @idp,
        @ide
    );

    SET @idl = SCOPE_IDENTITY();

    -- Devolver o lote criado.
    SELECT
        L.idl,
        L.codigo,
        P.nome,
        P.EAN AS ean,
        L.dataProducao,
        L.dataValidade,
        L.quantInicial,
        L.paisOrigem,
        L.estado
    FROM LOTE L
    INNER JOIN PRODUTO P ON P.idp = L.idp
    WHERE L.idl = @idl;
END;
GO

/*
   Regista um novo evento associado a um lote.
   Depois de inserir o evento, calcula o seu hash e cria automaticamente
   o respetivo bloco no BookLedger, ligado ao bloco anterior do mesmo lote.
*/
CREATE PROCEDURE dbo.usp_RegistarEvento
    @tipo NVARCHAR(50),
    @dataHora DATETIME2,
    @localizacao NVARCHAR(250),
    @latitude DECIMAL(9,6) = NULL,
    @longitude DECIMAL(9,6) = NULL,
    @temperatura DECIMAL(5,2) = NULL,
    @observacoes NVARCHAR(200) = NULL,
    @ordem INT,
    @idEmpresa INT,
    @idl INT,
    @idu INT,
    @idEventocorrigido INT = NULL,
    @motivoCorrecao NVARCHAR(500) = NULL,
    @papel NVARCHAR(30) = NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @ide INT, @nonce BIGINT, @hashAnterior CHAR(64), @hashAtual CHAR(64);
    DECLARE @texto VARCHAR(2000);

    BEGIN TRANSACTION;

    -- Bloqueia os registos do lote enquanto calcula o bloco anterior.
    SELECT @hashAnterior = hash_atual
    FROM BOOKLEDGER WITH (UPDLOCK, HOLDLOCK)
    WHERE idl = @idl
      AND idb = (SELECT MAX(idb) FROM BOOKLEDGER WHERE idl = @idl);

    IF @hashAnterior IS NULL
        SET @hashAnterior = REPLICATE('0',64);

    SET @nonce = ABS(CONVERT(BIGINT, CHECKSUM(NEWID())));
    IF @nonce < 0 SET @nonce = @nonce * -1;

    INSERT INTO EVENTO
    (
        tipo, dataHora, localizacao, latitude, longitude, temperatura,
        observacoes, idEventocorrigido, motivoCorrecao, papel,
        ordem, idEmpresa, idl, idu
    )
    VALUES
    (
        @tipo, @dataHora, @localizacao, @latitude, @longitude, @temperatura,
        @observacoes, @idEventocorrigido, @motivoCorrecao, @papel,
        @ordem, @idEmpresa, @idl, @idu
    );

    SET @ide = SCOPE_IDENTITY();

    -- Calcula diretamente o SHA-256, sem utilizar uma função criada pelo utilizador.
    SET @texto =
        CONVERT(VARCHAR(20), @idl) + '|' +
        CONVERT(VARCHAR(20), @ide) + '|' +
        CONVERT(VARCHAR(50), @tipo) + '|' +
        CONVERT(VARCHAR(20), @idEmpresa) + '|' +
        CONVERT(VARCHAR(250), @localizacao) + '|' +
        CONVERT(VARCHAR(30), @dataHora, 126) + '|' +
        ISNULL(CONVERT(VARCHAR(20), @temperatura), 'NULL') + '|' +
        @hashAnterior + '|' +
        CONVERT(VARCHAR(30), @nonce);

    SET @hashAtual = CONVERT(CHAR(64), HASHBYTES('SHA2_256', @texto), 2);

    INSERT INTO BOOKLEDGER (hash_anterior, hash_atual, nonce, ide, idu, idl)
    VALUES (@hashAnterior, @hashAtual, @nonce, @ide, @idu, @idl);

    COMMIT TRANSACTION;

    SELECT @ide AS idEvento, @hashAtual AS hashActual;
END;
GO

/*
   Regista uma venda de um lote numa loja.
   Verifica se o lote não foi recolhido e se existe quantidade suficiente
   recebida nessa loja, descontando as vendas anteriores.
*/
CREATE PROCEDURE dbo.usp_RegistarVenda
    @idl INT,
    @idLoja INT,
    @quantidade DECIMAL(12,3),
    @preco_unitario DECIMAL(10,2),
    @idu INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @recebido DECIMAL(12,3), @vendido DECIMAL(12,3);

    BEGIN TRANSACTION;

    IF EXISTS (SELECT 1 FROM LOTE WHERE idl=@idl AND estado='Recolhido')
    BEGIN
        ROLLBACK TRANSACTION;
        RAISERROR('Nao e permitido vender um lote recolhido.',16,1);
        RETURN;
    END;

    SELECT @recebido = ISNULL(SUM(quantidade),0)
    FROM RECECAO WITH (UPDLOCK, HOLDLOCK)
    WHERE idl=@idl AND idLoja=@idLoja;

    SELECT @vendido = ISNULL(SUM(quantidade),0)
    FROM VENDA WITH (UPDLOCK, HOLDLOCK)
    WHERE idl=@idl AND idLoja=@idLoja;

    IF @quantidade <= 0 OR @quantidade > (@recebido - @vendido)
    BEGIN
        ROLLBACK TRANSACTION;
        RAISERROR('Quantidade indisponivel na loja.',16,1);
        RETURN;
    END;

    INSERT INTO VENDA (data_hora, quantidade, preco_unitario, idl, idLoja)
    VALUES (SYSDATETIME(), @quantidade, @preco_unitario, @idl, @idLoja);

    COMMIT TRANSACTION;
END;
GO

/*
   Verifica a cadeia BookLedger de um lote.
   Confirma se cada hash anterior corresponde ao hash do bloco anterior
   e recalcula o hash de cada evento. Guarda o resultado na AUDITORIA.
*/
CREATE PROCEDURE dbo.usp_ValidarCadeiaLote
    @idl INT,
    @idu INT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @idb INT, @ide INT, @hashGuardado CHAR(64), @hashAnterior CHAR(64);
    DECLARE @hashEsperado CHAR(64), @hashRecalculado CHAR(64);
    DECLARE @texto VARCHAR(2000);
    DECLARE @tipo NVARCHAR(50), @idEmpresa INT, @localizacao NVARCHAR(250);
    DECLARE @dataHora DATETIME2, @temperatura DECIMAL(5,2), @nonce BIGINT;
    DECLARE @resultado NVARCHAR(20) = 'Valida', @descricao NVARCHAR(500) = 'Cadeia valida';

	-- Apenas administradores podem executar a validação.
    IF NOT EXISTS (
        SELECT 1
        FROM UTILIZADOR
        WHERE idu = @idu
          AND perfil = 'Administrador'
    )
        THROW 50010, 'Apenas um administrador pode validar o BookLedger.', 1;

    -- Confirmar que o lote existe.
    IF NOT EXISTS (SELECT 1 FROM LOTE WHERE idl = @idl)
        THROW 50011, 'Lote inexistente.', 1;

    -- Detetar eventos que não tenham bloco no BookLedger.
    SELECT TOP (1) @ide = E.ide
    FROM EVENTO E
    LEFT JOIN BOOKLEDGER B ON B.ide = E.ide
    WHERE E.idl = @idl
      AND B.idb IS NULL
    ORDER BY E.ide;

    IF @ide IS NOT NULL
    BEGIN
        SET @resultado = 'Invalida';
        SET @descricao = 'Evento sem registo no BookLedger: '
                         + CONVERT(VARCHAR(20), @ide);

        INSERT INTO AUDITORIA (resultado, descricao, idu, idl, idb)
        VALUES (@resultado, @descricao, @idu, @idl, NULL);

        SELECT @resultado AS resultado, @descricao AS descricao;
        RETURN;
    END;

    SET @hashAnterior = REPLICATE('0',64);

    DECLARE c CURSOR LOCAL FAST_FORWARD FOR
        SELECT b.idb, b.ide, b.hash_anterior, b.hash_atual, b.nonce,
               e.tipo, e.idEmpresa, e.localizacao, e.dataHora, e.temperatura
        FROM BOOKLEDGER b
        INNER JOIN EVENTO e ON e.ide=b.ide
        WHERE b.idl=@idl
        ORDER BY b.idb;

    OPEN c;
    FETCH NEXT FROM c INTO @idb,@ide,@hashGuardado,@hashEsperado,@nonce,
                           @tipo,@idEmpresa,@localizacao,@dataHora,@temperatura;

    WHILE @@FETCH_STATUS=0
    BEGIN
        IF @hashGuardado <> @hashAnterior
        BEGIN
            SET @resultado='Invalida';
            SET @descricao='Encadeamento quebrado no bloco ' + CONVERT(VARCHAR(20),@idb);
            BREAK;
        END;

        -- Recalcula o hash com a mesma composição utilizada ao registar o evento.
        SET @texto =
            CONVERT(VARCHAR(20), @idl) + '|' +
            CONVERT(VARCHAR(20), @ide) + '|' +
            CONVERT(VARCHAR(50), @tipo) + '|' +
            CONVERT(VARCHAR(20), @idEmpresa) + '|' +
            CONVERT(VARCHAR(250), @localizacao) + '|' +
            CONVERT(VARCHAR(30), @dataHora, 126) + '|' +
            ISNULL(CONVERT(VARCHAR(20), @temperatura), 'NULL') + '|' +
            @hashGuardado + '|' +
            CONVERT(VARCHAR(30), @nonce);

        SET @hashRecalculado = CONVERT(CHAR(64), HASHBYTES('SHA2_256', @texto), 2);

        IF @hashRecalculado <> @hashEsperado
        BEGIN
            SET @resultado='Invalida';
            SET @descricao='Hash diferente no bloco ' + CONVERT(VARCHAR(20),@idb);
            BREAK;
        END;

        SET @hashAnterior=@hashEsperado;
        FETCH NEXT FROM c INTO @idb,@ide,@hashGuardado,@hashEsperado,@nonce,
                               @tipo,@idEmpresa,@localizacao,@dataHora,@temperatura;
    END;

    CLOSE c;
    DEALLOCATE c;

    INSERT INTO AUDITORIA (resultado,descricao,idu,idl,idb)
    VALUES (@resultado,@descricao,@idu,@idl,@idb);

    SELECT @resultado AS resultado, @descricao AS descricao;
END;
GO

/*
   Cria um alerta para um lote, recebendo a prioridade, gravidade e motivo.
   Pode ser chamada por outras procedures ou pela aplicação.
*/
CREATE PROCEDURE dbo.usp_GerarAlerta
    @idl INT,
    @prioridade NVARCHAR(20),
    @gravidade TINYINT,
    @motivo NVARCHAR(500)
AS
BEGIN
    INSERT INTO ALERTA (prioridade,gravidade,motivo,idl)
    VALUES (@prioridade,@gravidade,@motivo,@idl);
END;
GO

/* =========================
   3. TRIGGERS
   ========================= */

CREATE TRIGGER dbo.tr_BookLedger_Imutavel
ON BOOKLEDGER
INSTEAD OF UPDATE, DELETE
AS
BEGIN
    RAISERROR('Os blocos do BookLedger nao podem ser alterados nem apagados.',16,1);
    ROLLBACK TRANSACTION;
END;
GO

CREATE TRIGGER dbo.tr_Venda_LoteRecolhido
ON VENDA
AFTER INSERT
AS
BEGIN
    IF EXISTS
    (
        SELECT 1
        FROM inserted i
        INNER JOIN LOTE l ON l.idl=i.idl
        WHERE l.estado='Recolhido'
    )
    BEGIN
        RAISERROR('Nao e permitido vender lotes recolhidos.',16,1);
        ROLLBACK TRANSACTION;
    END;
END;
GO

CREATE TRIGGER dbo.tr_Evento_AlertaTemperatura
ON EVENTO
AFTER INSERT
AS
BEGIN
    INSERT INTO ALERTA (prioridade,gravidade,motivo,idl)
    SELECT 'Alta',4,
           'Temperatura fora dos limites do produto: ' + l.codigo,
           i.idl
    FROM inserted i
    INNER JOIN LOTE l ON l.idl=i.idl
    INNER JOIN PRODUTO p ON p.idp=l.idp
    WHERE i.temperatura IS NOT NULL
      AND (i.temperatura < p.tempMin OR i.temperatura > p.tempMax);
END;
GO

CREATE TRIGGER dbo.tr_Lote_Recolhido_Alerta
ON LOTE
AFTER UPDATE
AS
BEGIN
    INSERT INTO ALERTA (prioridade,gravidade,motivo,idl)
    SELECT 'Alta',4,'Lote recolhido: ' + i.codigo,i.idl
    FROM inserted i
    INNER JOIN deleted d ON d.idl=i.idl
    WHERE i.estado='Recolhido' AND d.estado<>'Recolhido';
END;
GO

CREATE PROCEDURE dbo.usp_RegistarVendaComData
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
    WHERE idl = @idl AND idLoja = @idLoja AND data_hora <= @data_hora;

    SELECT @vendido = ISNULL(SUM(quantidade), 0)
    FROM dbo.VENDA WITH (UPDLOCK, HOLDLOCK)
    WHERE idl = @idl AND idLoja = @idLoja AND data_hora <= @data_hora;

    IF @quantidade <= 0 OR @preco_unitario < 0 OR @quantidade > (@recebido - @vendido)
    BEGIN
        ROLLBACK TRANSACTION;
        THROW 51003, 'Quantidade indisponivel na loja para a data da venda.', 1;
    END;

    INSERT INTO dbo.VENDA (data_hora, quantidade, preco_unitario, idl, idLoja)
    VALUES (@data_hora, @quantidade, @preco_unitario, @idl, @idLoja);

    COMMIT TRANSACTION;
END;
GO

USE ProductTrace;
GO

CREATE OR ALTER PROCEDURE dbo.usp_CriarLote
    @codigo VARCHAR(50),
    @EAN BIGINT,
    @dataProducao DATE,
    @dataValidade DATE,
    @quantInicial DECIMAL(12,3),
    @paisOrigem NVARCHAR(50),
    @idu INT,
    @ideProdutor INT
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @ide INT;
    DECLARE @idp INT;
    DECLARE @idl INT;
    DECLARE @perfil NVARCHAR(50);

    SELECT
        @ide = ide,
        @perfil = perfil
    FROM dbo.UTILIZADOR
    WHERE idu = @idu;

    IF @perfil IS NULL
        THROW 50001, 'Utilizador inexistente.', 1;

    IF NOT EXISTS (
        SELECT 1 FROM dbo.EMPRESA WHERE ide = @ideProdutor
    )
        THROW 50002, 'Empresa produtora inexistente.', 1;

    IF @perfil = 'Administrador'
        SET @ide = @ideProdutor;
    ELSE IF @perfil = 'OperadorFornecedor' AND @ide = @ideProdutor
        SET @ide = @ideProdutor;
    ELSE
        THROW 50003, 'Sem permissao para criar um lote para esta empresa.', 1;

    SELECT @idp = idp
    FROM dbo.PRODUTO
    WHERE EAN = @EAN;

    IF @idp IS NULL
        THROW 50004, 'Produto inexistente.', 1;

    IF @dataValidade < @dataProducao
        THROW 50005, 'A validade nao pode ser anterior a producao.', 1;

    IF @quantInicial <= 0
        THROW 50006, 'A quantidade tem de ser superior a zero.', 1;

    IF EXISTS (SELECT 1 FROM dbo.LOTE WHERE codigo = @codigo)
        THROW 50007, 'Ja existe um lote com esse codigo.', 1;

    INSERT INTO dbo.LOTE
    (
        codigo, dataValidade, dataProducao,
        quantInicial, paisOrigem, idp, ide
    )
    VALUES
    (
        @codigo, @dataValidade, @dataProducao,
        @quantInicial, @paisOrigem, @idp, @ide
    );

    SET @idl = SCOPE_IDENTITY();

    SELECT
        L.idl,
        L.codigo,
        P.nome,
        P.EAN AS ean,
        L.dataProducao,
        L.dataValidade,
        L.quantInicial,
        L.paisOrigem,
        L.estado
    FROM dbo.LOTE L
    INNER JOIN dbo.PRODUTO P ON P.idp = L.idp
    WHERE L.idl = @idl;
END;
GO