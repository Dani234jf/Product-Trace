# Aplicação C — Consumidor e administração

## Executar no PowerShell

A partir da raiz do projeto

~~~powershell
cd apps/administrador
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --demo
~~~

O modo de demonstração usa dados fictícios em memória. Pesquisa `DEMO`
para encontrar os lotes de exemplo. Os dados não são gravados.

Para ler os CSV fornecidos

~~~powershell
.\.venv\Scripts\python.exe main.py --csv-dir "C:\Users\guilh\Downloads\csv\csv"
~~~

São lidos produtos.csv, lotes.csv, fornecedores.csv, eventos.csv e
certificacoes.csv. A leitura não altera os ficheiros.

## SQL Server

Executa `main.py` sem argumentos para usar SQL Server. Requer o ODBC Driver
18 e a base ProductTrace criada com o script principal do projeto.
O valor de `PRODUCTTRACE_CONNECTION_STRING` permite indicar a ligação.
A ligação predefinida usa localhost e a conta Windows.

## Funcionalidades

- Pesquisa de lotes por código ou EAN.
- Percurso cronológico, dados do produto, documentos e certificações.
- Estatísticas globais de lotes, alertas graves ativos, validade e transporte.
- Lotes produzidos no último mês por empresa e país de origem.
- Gráfico mensal das leituras de temperatura fora do intervalo do produto.

O gráfico conta leituras fora do intervalo. Os dados disponíveis nesta consulta
não permitem concluir a duração de cada quebra da cadeia de frio.
O indicador de transporte considera o último evento de transporte quando
este é também o último evento do lote.

## Limitações

Esta aplicação cobre a consulta e os indicadores descritos acima.
Não inclui validação do BookLedger, demonstração de fraude, gestão de
utilizadores nem autenticação por perfil. Estes requisitos da aplicação C
continuam por implementar. A ligação SQL real deve ser verificada com a
instância do grupo.

## Testes

~~~powershell
python -m unittest discover -s tests -v
~~~
