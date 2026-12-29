# TraceFood — Aplicação B: Lojas

Aplicação Tkinter para gerir receções, existências, vendas e alertas de uma loja.
Segue a organização visual da aplicação de fornecedores, com navegação lateral,
dashboard, tabelas e formulários.

## Executar no VS Code (Windows)

Abre a pasta do repositório no VS Code e, no terminal PowerShell, executa

~~~powershell
cd apps/loja
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
~~~

É necessário Python 3.10 ou superior, Tkinter, Microsoft ODBC Driver 18 for
SQL Server e uma base ProductTrace criada e preenchida com o SQL do projeto.
O esquema de referência é `database/scripts/ProductTrace_SQL_procedures_triggers.sql`,
que inclui RECECAO e dbo.usp_RegistarVenda. Os lotes precisam de receções para
terem stock nesta loja.

Por omissão, a ligação usa localhost e ProductTrace com a conta Windows.
Para outro servidor, define a variável de ambiente antes de executar

~~~powershell
$env:PRODUCTTRACE_CONNECTION_STRING = "DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=ProductTrace;Trusted_Connection=yes;"
~~~

## Utilização

O ecrã inicial permite selecionar uma loja e um gestor associados na base.
Esta seleção serve para demonstração local e não autentica o utilizador.
Na integração final, o contexto deve ser fornecido pela sessão autenticada
da aplicação.

- **Dashboard** mostra lotes recebidos, vendas, receita e alertas graves.
- **Existências** calcula o recebido menos o vendido por lote e loja.
- **Receções** regista entradas com a hora do servidor.
- **Vendas** usa dbo.usp_RegistarVenda para verificar a disponibilidade e a
  recolha. A procedure usa a hora do servidor.
- **Alertas** filtra por prioridade e nível, permite resolver alertas e guardar
  a preferência de notificações do gestor. A aplicação verifica alertas de
  prioridade alta a cada 60 segundos enquanto estiver aberta.

Os alertas pertencem ao lote na base de dados. Resolver um alerta afeta todas
as lojas que receberam esse lote.

Os CSV fornecidos serviram de referência para os campos de lojas, lotes e
vendas. Esta aplicação não importa vendas históricas nem carrega dados de
referência. Essas operações devem ser feitas no carregamento da base.

## Testes locais

~~~powershell
python -m unittest discover -s tests -v
~~~

Executa o comando a partir de `apps/loja`. Os testes usam uma ligação simulada
e não substituem a verificação com uma instância SQL Server.
