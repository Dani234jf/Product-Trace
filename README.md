# TraceFood — Sistema de Rastreabilidade Alimentar

Projeto académico desenvolvido no âmbito da unidade curricular de **Bases de Dados**, da Licenciatura em Engenharia Informática da Universidade da Beira Interior (UBI), 2026/2027.

O TraceFood é um sistema de rastreabilidade alimentar que acompanha os produtos ao longo da cadeia de abastecimento, desde a produção até à venda ao consumidor. Utiliza **Microsoft SQL Server**, aplicações cliente desenvolvidas em **Python/Tkinter** e um mecanismo de integridade baseado em SHA-256, denominado **BookLedger**.

## Funcionalidades

- Gestão de produtos, empresas, lojas e lotes.
- Autenticação e controlo de acessos por perfil.
- Registo de eventos e acompanhamento da cadeia de abastecimento.
- Selagem dos eventos através do BookLedger.
- Registo de correções sem alteração dos eventos originais.
- Associação de documentos aos eventos.
- Importação de eventos através de ficheiros CSV.
- Gestão de receções, vendas e existências.
- Geração e gestão de alertas.
- Consulta da rastreabilidade dos produtos.
- Validação da integridade das cadeias e registo de auditoria.
- Estatísticas operacionais e globais.

## Aplicações

| Aplicação | Perfil | Funcionalidades principais |
|---|---|---|
| Fornecedores e intermediários | OperadorFornecedor | Gestão de lotes, eventos, correções, documentos, importação CSV e alertas. |
| Lojas | GestorLoja | Receções, vendas, existências, alertas e estatísticas da loja. |
| Consumidor e administração | Consumidor / Administrador | Rastreabilidade, validação do BookLedger, auditoria e estatísticas globais. |

## Tecnologias

- **Python** — lógica das aplicações.
- **Tkinter / ttk** — interfaces gráficas.
- **Microsoft SQL Server** — sistema de gestão de base de dados.
- **pyodbc** — comunicação com a base de dados.
- **SHA-256** — integridade e selagem dos eventos.
- **Matplotlib** — visualização de estatísticas.

## Estrutura do projeto

```text
Product-Trace/
├── TraceFood.bat
├── apps/
│   ├── common/
│   ├── fornecedor/
│   ├── loja/
│   └── administrador/
├── database/
│   └── scripts/
├── data/
├── docs/
└── tests/
```

## Execução

### 1. Clonar o repositório

```bash
git clone https://github.com/Dani234jf/Product-Trace.git
cd Product-Trace
```

### 2. Criar e configurar a base de dados

1. Abrir o **SQL Server Management Studio (SSMS)**.
2. Ligar à instância do SQL Server pretendida.
3. Navegar até à pasta `database/scripts/` do projeto.
4. Abrir e executar os scripts SQL pela ordem indicada no projeto.
5. Confirmar que a base de dados e as respetivas tabelas, procedimentos, triggers e dados iniciais foram criados corretamente.

**Nota:** A execução dos scripts deve ser feita numa instância SQL Server acessível às aplicações. Se a base de dados estiver alojada num servidor remoto, poderá ser necessário estabelecer primeiro uma ligação VPN.

### 3. Configurar as aplicações

- Garantir que o Python está instalado.
- Instalar as dependências necessárias para as aplicações.
- Configurar os parâmetros de ligação à base de dados, incluindo servidor, nome da base de dados e credenciais.
- Confirmar que a ligação ao SQL Server está funcional.

### 4. Iniciar o TraceFood

O projeto inclui o ficheiro `TraceFood.bat` na raiz, que permite iniciar as aplicações através de um menu.

**Windows — Explorador de Ficheiros:**

Fazer duplo clique em `TraceFood.bat`.

**Windows — CMD:**

```cmd
cd /d "caminho\para\Product-Trace"
TraceFood.bat
```

Será apresentado o seguinte menu:

```text
==========================
       TRACEFOOD
==========================
1. Fornecedores
2. Loja
3. Consumidor e administracao
0. Sair
```

Selecionar a aplicação pretendida através da tecla correspondente:

- `1` — Aplicação de Fornecedores
- `2` — Aplicação de Loja
- `3` — Aplicação de Consumidor e Administração
- `0` — Sair

## BookLedger

O BookLedger é o mecanismo de integridade do sistema, inspirado no conceito de blockchain.

Cada evento é associado a um bloco que contém:
- Identificador do evento e do lote.
- Hash do bloco anterior.
- Hash SHA-256 do bloco atual.
- Nonce.
- Data e hora do registo.

Os blocos são encadeados individualmente por lote. A validação recalcula os hashes e verifica a continuidade da cadeia, permitindo detetar alterações nos registos.

## Segurança

- Autenticação através de palavras-passe armazenadas como hashes.
- Controlo de acessos baseado em perfis.
- Consultas parametrizadas.
- Separação dos dados por empresa e loja.
- Imutabilidade dos blocos do BookLedger.
- Registo das validações na auditoria.

## Contexto académico

Trabalho Prático de Bases de Dados — 2026/2027  
Universidade da Beira Interior  
Departamento de Informática — Engenharia Informática

**Estado:** Em desenvolvimento.