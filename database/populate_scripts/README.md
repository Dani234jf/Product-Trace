# ProductTrace — ETL de importação CSV para SQL Server

Este pacote importa os CSV da pasta `csv/` para a base de dados `ProductTrace`, respeitando as chaves estrangeiras do esquema fornecido e usando as procedures existentes para criar lotes, eventos/BookLedger e auditorias.

## Conteúdo

```text
producttrace_etl/
├── etl_producttrace.py
├── README.md
├── csv/
│   ├── fornecedores.csv
│   ├── certificacoes.csv
│   ├── lojas.csv
│   ├── produtos.csv
│   ├── lotes.csv
│   ├── eventos.csv
│   ├── vendas.csv
│   ├── utilizadores.csv   # gerado para teste
│   └── rececoes.csv       # gerado para teste
└── sql/
    └── usp_RegistarVendaComData.sql
```

## Requisitos

- Python 3.10 ou superior.
- SQL Server com a base de dados `ProductTrace` e as tabelas, constraints, procedures e triggers do script SQL fornecido.
- Microsoft ODBC Driver 18 for SQL Server (ou outro driver configurado em `SQL_DRIVER`).
- Pacote Python `pyodbc`.

Instalação do pacote Python:

```bash
python -m pip install pyodbc
```

## Configuração e execução

Por omissão, o script procura `csv/` na mesma pasta que `etl_producttrace.py` e liga-se a `localhost`, base de dados `ProductTrace`, com autenticação integrada.

Windows PowerShell, autenticação integrada:

```powershell
$env:SQL_SERVER = "localhost"
$env:SQL_DATABASE = "ProductTrace"
python .\etl_producttrace.py
```

Autenticação SQL:

```powershell
$env:SQL_SERVER = "localhost"
$env:SQL_DATABASE = "ProductTrace"
$env:SQL_TRUSTED = "no"
$env:SQL_USER = "utilizador_sql"
$env:SQL_PASSWORD = " palavra-passe "
python .\etl_producttrace.py
```

Para indicar outra pasta CSV:

```bash
python etl_producttrace.py --csv-dir "./csv"
```

O script instala/atualiza automaticamente `dbo.usp_RegistarVendaComData`. As procedures `dbo.usp_CriarLote`, `dbo.usp_RegistarEvento` e `dbo.usp_ValidarCadeiaLote` têm de existir previamente. Execute primeiro o script original de criação da base de dados, tabelas, procedures e triggers.

> Em produção, configure corretamente encriptação e certificados ODBC. `SQL_TRUST_CERT=yes` é apenas uma configuração prática para ambientes locais de desenvolvimento.

## Ordem de importação

1. `EMPRESA`: importa os fornecedores e cria empresas sintéticas para os GLN presentes em `lojas.csv` que ainda não existam em `fornecedores.csv`.
2. `CERTIFICADO` e `LOJA`: associa certificações à empresa e cria as lojas.
3. `UTILIZADOR`: cria Administradores, OperadoresFornecedor e GestoresLoja.
4. `PRODUTO`.
5. `LOTE`: chama `dbo.usp_CriarLote`.
6. `EVENTO`: chama `dbo.usp_RegistarEvento`; a procedure gera o respetivo bloco `BOOKLEDGER`. Os eventos são importados por lote e ordem.
7. `DOCUMENTO` e `EVENTO_DOCUMENTO`: são criados/associados quando `documento_tipo` e `documento_ref` estão ambos preenchidos.
8. `RECECAO`.
9. `VENDA`: chama `dbo.usp_RegistarVendaComData`, preservando a data/hora do CSV e verificando o stock recebido e vendido até esse instante.
10. `AUDITORIA`: chama `dbo.usp_ValidarCadeiaLote` para cada lote importado.

O ETL é reexecutável para os registos com chaves naturais disponíveis: GLN, EAN, código de lote, (lote, ordem) do evento e combinações de receção/venda. A tabela `CERTIFICADO` não tem uma constraint única no esquema original; o script verifica `ide + numero` antes de inserir.

## Formato dos CSV

Todos os ficheiros usam `;` como delimitador e UTF-8. Os cabeçalhos devem ser mantidos.

### CSV de origem

`fornecedores.csv`

```csv
gln;id_fiscal;nome;tipo;pais;morada;cidade
5603045499874;510939759;Frutas da Gardunha, Lda.;Produtor;PT;Estrada da Gardunha, 12;Fundão
```

`certificacoes.csv`

```csv
gln;certificacao;organismo;numero;validade
5603045499874;GLOBALG.A.P.;SGS Portugal;GGN-4063061852371;2027-03-31
```

`lojas.csv`

```csv
codigo_loja;gln;cidade;responsavel
LIS01;5609524929894;Lisboa;Ana Ribeiro
```

Foi acrescentada uma segunda loja `COV01`, porque o exemplo de `vendas.csv` usa esse código. O GLN, responsável e restante informação dessa loja são dados fictícios.

`produtos.csv`

```csv
codigo_ean;nome;categoria;descricao;unidade;validade_dias;temp_min;temp_max;conservacao
5602640478901;Mirtilo do Fundão (125 g);Fruta;Mirtilo fresco em cuvete de 125 g;emb;14;0.00;4.00;Refrigerado, 0 a 4 °C
```

`lotes.csv`

```csv
codigo_lote;codigo_ean;data_producao;data_validade;quantidade;pais_origem;gln_produtor
MIR-FUN-2026-007;5602640478901;2026-07-14;2026-07-28;2400;PT;5603045499874
```

`eventos.csv`

```csv
codigo_lote;ordem;tipo_evento;data_hora;gln_entidade;localizacao;latitude;longitude;temperatura;documento_tipo;documento_ref;ordem_corrigida;observacoes
MIR-FUN-2026-007;1;Producao;2026-07-14T06:30:00;5603045499874;Pomar, Alcongosta (Fundão);40.1180;-7.4870;;;;;Colheita manual
```

O CSV incluído contém ainda três eventos fictícios: transporte a 7,50 °C, armazenamento a -1,50 °C e expedição a 3,00 °C. Os dois primeiros estão fora dos limites do produto (0–4 °C) e devem disparar `tr_Evento_AlertaTemperatura`. O evento de transporte inclui um documento para testar `DOCUMENTO` e `EVENTO_DOCUMENTO`.

`vendas.csv`

```csv
codigo_lote;codigo_loja;data_hora;quantidade;preco_unitario
MIR-FUN-2026-007;COV01;2026-07-16T14:17:00;304;2.49
```

### CSV complementares gerados

`utilizadores.csv`

```csv
username;password_hash;perfil;notificacao;gln_empresa;codigo_loja
```

Inclui um Administrador e um OperadorFornecedor para cada GLN de empresa (produtor e retalhistas), além de um GestorLoja para cada loja. O esquema fornecido não permite associar diretamente Administradores a EMPRESA: `ide` e `idl` têm de ser `NULL`. Assim, `gln_empresa` para Administradores é apenas uma referência auxiliar usada pelo ETL para escolher o administrador na fase de auditoria; não é gravada como FK.

As palavras-passe de teste são `ChangeMe123!`. Os hashes no CSV usam o formato `pbkdf2_sha256$600000$salt_base64$hash_base64`. Confirme/adapte o formato ao mecanismo de autenticação da sua aplicação antes de usar estes utilizadores fora de testes.

`rececoes.csv`

```csv
codigo_lote;codigo_loja;data_hora;quantidade
MIR-FUN-2026-007;LIS01;2026-07-16T08:00:00;300
MIR-FUN-2026-007;COV01;2026-07-16T08:00:00;600
```

As duas receções antecedem a venda das 14:17. A receção em `COV01` disponibiliza 600 unidades, pelo que a venda de 304 unidades passa na validação de stock.

## Mapeamento e regras relevantes

- `fornecedores.csv.gln` → `EMPRESA.GLN`.
- Para cada GLN de loja não encontrado nos fornecedores, o script cria uma `EMPRESA` retalhista sintética, com NIPC e morada fictícios, porque `LOJA.GLN` tem FK para `EMPRESA.GLN`.
- `certificacoes.csv` → `CERTIFICADO`; `gln` é resolvido para `EMPRESA.ide`.
- `lojas.csv.codigo_loja` → `LOJA.codigoInterno`; `lojas.csv.gln` → `LOJA.GLN`.
- `lotes.csv.gln_produtor` resolve a empresa e o OperadorFornecedor usado por `usp_CriarLote`.
- `eventos.csv.gln_entidade` resolve `EVENTO.idEmpresa` e o OperadorFornecedor dessa empresa para `EVENTO.idu`.
- `eventos.csv.ordem_corrigida` é interpretado como o número `ordem` do evento original no mesmo lote, e convertido para `EVENTO.ide`. Para `tipo_evento=Correcao`, `observacoes` é usada como `motivoCorrecao`, porque o CSV não tem uma coluna própria para esse motivo.
- Um documento só é associado quando `documento_tipo` e `documento_ref` estão ambos preenchidos.
- `rececoes.csv` usa as colunas `codigo_lote;codigo_loja;data_hora;quantidade`.

## Alertas e auditoria

Os eventos de temperatura são registados pela `usp_RegistarEvento`, pelo que o trigger `tr_Evento_AlertaTemperatura` cria automaticamente os alertas. A auditoria é executada no fim, com `usp_ValidarCadeiaLote`, usando um utilizador com perfil `Administrador`.

Após a execução, pode inspecionar os resultados com:

```sql
SELECT * FROM dbo.ALERTA ORDER BY data_hora;
SELECT * FROM dbo.BOOKLEDGER ORDER BY idb;
SELECT * FROM dbo.AUDITORIA ORDER BY data_hora;
SELECT * FROM dbo.RECECAO ORDER BY data_hora;
SELECT * FROM dbo.VENDA ORDER BY data_hora;
```

## Limitações assumidas

- O script pressupõe que as tabelas e as procedures originais já foram criadas.
- Os dados sintéticos de NIPC, moradas, empresa de retalho, utilizadores e receções são apenas dados de demonstração.
- A procedure `usp_RegistarVenda` original não é modificada. É criada uma procedure complementar que aceita `@data_hora` e aplica a validação temporal do stock.
- A rotina é idempotente para reexecuções normais, mas não consegue reconstruir automaticamente um bloco BookLedger em falta para um evento que já exista; nesse caso interrompe a importação para evitar declarar uma cadeia íntegra quando não está.


## Correções e pré-requisitos dos dados

- O `utilizadores.csv` foi limpo das duas contas que apontavam para o GLN inexistente `5609524929895`. Mantém-se o GLN válido `5609524929894`.
- Para `LOTE`, a procedure `usp_CriarLote` continua a exigir um `OperadorFornecedor` associado ao GLN produtor. Não foi criado nenhum utilizador fictício nem inventada qualquer password.
- Para `EVENTO`, o ETL usa um operador técnico de importação existente. O GLN da entidade responsável continua a ser gravado em `EVENTO` através de `@idEmpresa`; a procedure fornecida não exige associação entre esse GLN e o utilizador que executa a importação.
- `rececoes.csv` não foi completado com quantidades inventadas. As vendas só serão importadas quando existir receção suficiente para o mesmo lote/loja até à data da venda. Os eventos `Recepcao` não incluem quantidades e, por isso, não permitem reconstruir automaticamente os registos de `RECECAO`.
- Confirma que `fornecedores.csv` contém todos os GLN usados em `eventos.csv` e `lotes.csv`, e que `lojas.csv` contém todas as lojas referenciadas em `vendas.csv` e `rececoes.csv`.
