
/* ============================================================
   ProductTrace - Base de Dados
   Microsoft SQL Server / T-SQL
   Script de criação: tabelas, relações, procedures e triggers.
   Os nomes das tabelas e dos atributos já existentes foram mantidos.
   ============================================================ */

-- Executar numa base de dados vazia.
-- CREATE DATABASE ProductTrace;
-- GO
-- USE ProductTrace;
-- GO

/* =========================
   1. TABELAS PRINCIPAIS
   ========================= */

CREATE TABLE PRODUTO
(
    idp INT IDENTITY(1,1) NOT NULL,
    EAN BIGINT NOT NULL,
    nome NVARCHAR(100) NOT NULL,
    categoria NVARCHAR(50) NOT NULL,
    descricao NVARCHAR(500) NULL,
    unidadeVenda NVARCHAR(30) NOT NULL,
    prazoValidade INT NOT NULL,
    tempMin DECIMAL(5,2) NOT NULL,
    tempMax DECIMAL(5,2) NOT NULL,
    conservacao NVARCHAR(200) NOT NULL,
    CONSTRAINT pk_produto PRIMARY KEY (idp),
    CONSTRAINT uq_produto_ean UNIQUE (EAN),
    CONSTRAINT ck_produto_prazoValidade CHECK (prazoValidade > 0),
    CONSTRAINT ck_produto_temperaturas CHECK (tempMin <= tempMax)
);
GO

CREATE TABLE EMPRESA
(
    ide INT IDENTITY(1,1) NOT NULL,
    GLN VARCHAR(13) NOT NULL,
    nome NVARCHAR(150) NOT NULL,
    NIPC VARCHAR(30) NOT NULL,
    pais NVARCHAR(50) NOT NULL,
    morada NVARCHAR(250) NOT NULL,
    tipo NVARCHAR(200) NOT NULL,
    cidade NVARCHAR(100) NULL,
    CONSTRAINT pk_empresa PRIMARY KEY (ide),
    CONSTRAINT uq_empresa_gln UNIQUE (GLN),
    CONSTRAINT uq_empresa_nipc UNIQUE (NIPC)
);
GO

CREATE TABLE LOJA
(
    idl INT IDENTITY(1,1) NOT NULL,
    GLN VARCHAR(13) NOT NULL,
    codigoInterno NVARCHAR(30) NOT NULL,
    cidade NVARCHAR(100) NOT NULL,
    responsavel NVARCHAR(150) NOT NULL,
    CONSTRAINT pk_loja PRIMARY KEY (idl),
    CONSTRAINT uq_loja_gln UNIQUE (GLN),
    CONSTRAINT uq_loja_codigo_interno UNIQUE (codigoInterno),
    CONSTRAINT fk_loja_empresa FOREIGN KEY (GLN) REFERENCES EMPRESA(GLN)
);
GO

CREATE TABLE CERTIFICADO
(
    idc INT IDENTITY(1,1) NOT NULL,
    nome NVARCHAR(100) NOT NULL,
    organismoEmissor NVARCHAR(150) NOT NULL,
    dataValidade DATE NOT NULL,
    numero NVARCHAR(20) NOT NULL,
    ide INT NOT NULL,
    CONSTRAINT pk_certificado PRIMARY KEY (idc),
    CONSTRAINT fk_certificado_empresa FOREIGN KEY (ide) REFERENCES EMPRESA(ide)
);
GO

CREATE TABLE LOTE
(
    idl INT IDENTITY(1,1) NOT NULL,
    codigo VARCHAR(50) NOT NULL,
    dataValidade DATE NOT NULL,
    dataProducao DATE NOT NULL,
    quantInicial DECIMAL(12,3) NOT NULL,
    paisOrigem NVARCHAR(50) NOT NULL,
    estado NVARCHAR(20) NOT NULL
        CONSTRAINT df_lote_estado DEFAULT 'Disponivel',
    idp INT NOT NULL,
    ide INT NOT NULL,
    CONSTRAINT pk_lote PRIMARY KEY (idl),
    CONSTRAINT uq_lote_codigo UNIQUE (codigo),
    CONSTRAINT ck_lote_datas CHECK (dataValidade >= dataProducao),
    CONSTRAINT ck_lote_quantidade CHECK (quantInicial > 0),
    CONSTRAINT ck_lote_estado CHECK (estado IN ('Disponivel','Esgotado','Recolhido')),
    CONSTRAINT fk_lote_produto FOREIGN KEY (idp) REFERENCES PRODUTO(idp),
    CONSTRAINT fk_lote_empresa FOREIGN KEY (ide) REFERENCES EMPRESA(ide)
);
GO

CREATE TABLE UTILIZADOR
(
    idu INT IDENTITY(1,1) NOT NULL,
    username NVARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    perfil NVARCHAR(30) NOT NULL,
    notificacao BIT NOT NULL CONSTRAINT df_utilizador_notificacao DEFAULT 1,
    ide INT NULL,
    idl INT NULL,
    CONSTRAINT pk_utilizador PRIMARY KEY (idu),
    CONSTRAINT uq_utilizador_username UNIQUE (username),
    CONSTRAINT ck_utilizador_perfil CHECK
        (perfil IN ('Administrador','OperadorFornecedor','GestorLoja','Consumidor')),
    CONSTRAINT ck_utilizador_associacao CHECK
    (
        (perfil IN ('Administrador','Consumidor') AND ide IS NULL AND idl IS NULL)
        OR (perfil = 'OperadorFornecedor' AND ide IS NOT NULL AND idl IS NULL)
        OR (perfil = 'GestorLoja' AND ide IS NULL AND idl IS NOT NULL)
    ),
    CONSTRAINT fk_utilizador_empresa FOREIGN KEY (ide) REFERENCES EMPRESA(ide),
    CONSTRAINT fk_utilizador_loja FOREIGN KEY (idl) REFERENCES LOJA(idl)
);
GO

CREATE TABLE EVENTO
(
    ide INT IDENTITY(1,1) NOT NULL,
    tipo NVARCHAR(50) NOT NULL,
    dataHora DATETIME2 NOT NULL,
    localizacao NVARCHAR(250) NOT NULL,
    latitude DECIMAL(9,6) NULL,
    longitude DECIMAL(9,6) NULL,
    temperatura DECIMAL(5,2) NULL,
    observacoes NVARCHAR(200) NULL,
    idEventocorrigido INT NULL,
    motivoCorrecao NVARCHAR(500) NULL,
    papel NVARCHAR(30) NULL,
    ordem INT NOT NULL,
    idEmpresa INT NOT NULL,
    idl INT NOT NULL,
    idu INT NOT NULL,
    CONSTRAINT pk_evento PRIMARY KEY (ide),
    CONSTRAINT uq_evento_ide_lote UNIQUE (ide, idl),
    CONSTRAINT uq_evento_ordem_lote UNIQUE (idl, ordem),
    CONSTRAINT ck_evento_latitude CHECK (latitude IS NULL OR latitude BETWEEN -90 AND 90),
    CONSTRAINT ck_evento_longitude CHECK (longitude IS NULL OR longitude BETWEEN -180 AND 180),
    CONSTRAINT ck_evento_nao_corrigir_se_proprio CHECK
        (idEventocorrigido IS NULL OR idEventocorrigido <> ide),
    CONSTRAINT fk_evento_correcao FOREIGN KEY (idEventocorrigido, idl)
        REFERENCES EVENTO(ide, idl),
    CONSTRAINT fk_evento_empresa FOREIGN KEY (idEmpresa) REFERENCES EMPRESA(ide),
    CONSTRAINT fk_evento_lote FOREIGN KEY (idl) REFERENCES LOTE(idl),
    CONSTRAINT fk_evento_utilizador FOREIGN KEY (idu) REFERENCES UTILIZADOR(idu),
    CONSTRAINT ck_evento_correcao CHECK
    (
        (tipo = 'Correcao' AND idEventocorrigido IS NOT NULL AND motivoCorrecao IS NOT NULL)
        OR
        (tipo <> 'Correcao' AND idEventocorrigido IS NULL AND motivoCorrecao IS NULL)
    )
);
GO

CREATE TABLE DOCUMENTO
(
    idd INT IDENTITY(1,1) NOT NULL,
    tipo NVARCHAR(50) NOT NULL,
    referencia NVARCHAR(150) NOT NULL,
    dataEmissao DATE NULL,
    entidadeEmissora NVARCHAR(150) NULL,
    hashFicheiro CHAR(64) NULL,
    CONSTRAINT pk_documento PRIMARY KEY (idd)
);
GO

CREATE TABLE EVENTO_DOCUMENTO
(
    ide INT NOT NULL,
    idd INT NOT NULL,
    CONSTRAINT pk_evento_documento PRIMARY KEY (ide, idd),
    CONSTRAINT fk_evento_documento_evento FOREIGN KEY (ide) REFERENCES EVENTO(ide),
    CONSTRAINT fk_evento_documento_documento FOREIGN KEY (idd) REFERENCES DOCUMENTO(idd)
);
GO

CREATE TABLE BOOKLEDGER
(
    idb INT IDENTITY(1,1) NOT NULL,
    hash_anterior CHAR(64) NOT NULL,
    hash_atual CHAR(64) NOT NULL,
    nonce BIGINT NOT NULL,
    data_hora_registo DATETIME2 NOT NULL CONSTRAINT df_bookledger_data DEFAULT SYSDATETIME(),
    ide INT NOT NULL,
    idu INT NOT NULL,
    idl INT NOT NULL,
    CONSTRAINT pk_bookledger PRIMARY KEY (idb),
    CONSTRAINT uq_bookledger_evento UNIQUE (ide),
    CONSTRAINT uq_bookledger_idb_idl UNIQUE (idb, idl),
    CONSTRAINT ck_bookledger_nonce CHECK (nonce >= 0),
    CONSTRAINT ck_bookledger_hash_anterior CHECK
        (LEN(hash_anterior)=64 AND hash_anterior NOT LIKE '%[^0-9A-Fa-f]%'),
    CONSTRAINT ck_bookledger_hash_atual CHECK
        (LEN(hash_atual)=64 AND hash_atual NOT LIKE '%[^0-9A-Fa-f]%'),
    CONSTRAINT fk_bookledger_evento_lote FOREIGN KEY (ide, idl) REFERENCES EVENTO(ide, idl),
    CONSTRAINT fk_bookledger_utilizador FOREIGN KEY (idu) REFERENCES UTILIZADOR(idu)
);
GO

CREATE TABLE AUDITORIA
(
    ida INT IDENTITY(1,1) NOT NULL,
    data_hora DATETIME2 NOT NULL CONSTRAINT df_auditoria_data DEFAULT SYSDATETIME(),
    resultado NVARCHAR(20) NOT NULL,
    descricao NVARCHAR(500) NULL,
    idu INT NOT NULL,
    idl INT NOT NULL,
    idb INT NULL,
    CONSTRAINT pk_auditoria PRIMARY KEY (ida),
    CONSTRAINT ck_auditoria_resultado CHECK (resultado IN ('Valida','Invalida')),
    CONSTRAINT fk_auditoria_utilizador FOREIGN KEY (idu) REFERENCES UTILIZADOR(idu),
    CONSTRAINT fk_auditoria_lote FOREIGN KEY (idl) REFERENCES LOTE(idl),
    CONSTRAINT fk_auditoria_bookledger FOREIGN KEY (idb, idl) REFERENCES BOOKLEDGER(idb, idl)
);
GO

CREATE TABLE RECECAO
(
    idr INT IDENTITY(1,1) NOT NULL,
    data_hora DATETIME2 NOT NULL,
    quantidade DECIMAL(12,3) NOT NULL,
    idl INT NOT NULL,
    idLoja INT NOT NULL,
    CONSTRAINT pk_rececao PRIMARY KEY (idr),
    CONSTRAINT ck_rececao_quantidade CHECK (quantidade > 0),
    CONSTRAINT fk_rececao_lote FOREIGN KEY (idl) REFERENCES LOTE(idl),
    CONSTRAINT fk_rececao_loja FOREIGN KEY (idLoja) REFERENCES LOJA(idl)
);
GO

CREATE TABLE VENDA
(
    idv INT IDENTITY(1,1) NOT NULL,
    data_hora DATETIME2 NOT NULL,
    quantidade DECIMAL(12,3) NOT NULL,
    preco_unitario DECIMAL(10,2) NOT NULL,
    idl INT NOT NULL,
    idLoja INT NOT NULL,
    CONSTRAINT pk_venda PRIMARY KEY (idv),
    CONSTRAINT ck_venda_quantidade CHECK (quantidade > 0),
    CONSTRAINT ck_venda_preco CHECK (preco_unitario >= 0),
    CONSTRAINT fk_venda_lote FOREIGN KEY (idl) REFERENCES LOTE(idl),
    CONSTRAINT fk_venda_loja FOREIGN KEY (idLoja) REFERENCES LOJA(idl)
);
GO

CREATE TABLE ALERTA
(
    ida INT IDENTITY(1,1) NOT NULL,
    data_hora DATETIME2 NOT NULL CONSTRAINT df_alerta_data DEFAULT SYSDATETIME(),
    prioridade NVARCHAR(20) NOT NULL,
    gravidade TINYINT NOT NULL,
    motivo NVARCHAR(500) NOT NULL,
    estado NVARCHAR(20) NOT NULL CONSTRAINT df_alerta_estado DEFAULT 'Ativo',
    data_hora_resolucao DATETIME2 NULL,
    idl INT NOT NULL,
    iduResolucao INT NULL,
    CONSTRAINT pk_alerta PRIMARY KEY (ida),
    CONSTRAINT ck_alerta_prioridade CHECK (prioridade IN ('Alta','Media','Baixa')),
    CONSTRAINT ck_alerta_gravidade CHECK (gravidade BETWEEN 1 AND 4),
    CONSTRAINT ck_alerta_estado CHECK
    (
        (estado='Ativo' AND data_hora_resolucao IS NULL AND iduResolucao IS NULL)
        OR
        (estado='Resolvido' AND data_hora_resolucao IS NOT NULL AND iduResolucao IS NOT NULL)
    ),
    CONSTRAINT fk_alerta_lote FOREIGN KEY (idl) REFERENCES LOTE(idl),
    CONSTRAINT fk_alerta_utilizador FOREIGN KEY (iduResolucao) REFERENCES UTILIZADOR(idu)
);
GO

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
