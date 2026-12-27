# Demonstração temporária

No terminal PowerShell do VS Code, a partir da raiz do projeto

~~~powershell
cd apps/loja
python main.py --demo
~~~

Este modo usa exemplos fictícios em memória. Permite testar receções,
vendas, existências, alertas e estatísticas sem SQL Server ou pyodbc.
Ao fechar a aplicação, todas as alterações da demonstração desaparecem.

## Usar os CSV fornecidos

Para usar os exemplos de lojas, produtos, lotes e vendas

~~~powershell
python main.py --csv-dir "C:\Users\guilh\Downloads\csv\csv"
~~~

Os ficheiros são apenas lidos. Como não foi fornecido um CSV de receções,
o modo de demonstração simula uma receção por lote e loja com vendas,
na quantidade vendida mais 10 unidades. Os gestores são fictícios.
Este modo não gera alertas a partir dos CSV. Para testar os alertas,
usa `--demo`, que inclui dois alertas fictícios.

## Voltar ao SQL Server

Executa `python main.py` sem argumentos. A aplicação usa a configuração
habitual da ligação. Se a ligação falhar, podes selecionar os dados
temporários no ecrã inicial.

Para remover a demonstração, elimina apenas os ficheiros novos
`tracefood_loja/demo_service.py`, `tests/test_demo_service.py` e `DEMO.md` e retira as opções
`--demo` e `--csv-dir` e a seleção de demonstração de `main.py` e
`tracefood_loja/app.py`. Não é necessário limpar a base de dados.
