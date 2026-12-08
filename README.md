# Sistema de Rastreabilidade Alimentar

Projeto académico de Bases de Dados — UBI.

Sistema de rastreabilidade de produtos na cadeia de abastecimento, com SQL Server, aplicações Python/Tkinter e registo de integridade através do BookLedger.

## Estrutura

- `database/`: criação e manutenção da base de dados SQL Server.
- `apps/administrador/`: aplicação de administração.
- `apps/fornecedor/`: aplicação do operador de fornecedor.
- `apps/loja/`: aplicação do gestor de loja.
- `docs/`: documentação e decisões de arquitetura.
- `data/`: dados de teste autorizados.
- `tests/`: testes.

## Tecnologias

- Microsoft SQL Server
- Python / Tkinter
- SHA-256

## Começar

1. Clonar o repositório.
2. Executar os scripts SQL em `database/scripts/`, pela ordem indicada.
3. Configurar a ligação à base de dados.
4. Instalar as dependências da aplicação pretendida.
5. Executar a aplicação.

Os comandos concretos serão acrescentados quando a implementação estiver definida.

## Regras de colaboração

- Não colocar credenciais, palavras-passe ou tokens no repositório.
- Não versionar ambientes virtuais, bases de dados locais ou dados pessoais.
- Manter o script de criação da base de dados atualizado.
- Usar commits pequenos e descritivos.

**Estado:** Em desenvolvimento.
