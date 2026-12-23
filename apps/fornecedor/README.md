# TraceFood — Starter da Aplicação A

Base inicial em Python/Tkinter para a aplicação de produtores e intermediários do trabalho prático de Bases de Dados.

## Executar

Requisitos:
- Python 3.10 ou superior
- Tkinter (normalmente incluído na instalação de Python)

Na pasta do projeto:

```bash
python main.py
```

Credenciais demonstrativas:
- Utilizador: `operador`
- Palavra-passe: `demo123`

## O que já está implementado

- Ecrã de login demonstrativo;
- Janela principal com navegação lateral;
- Dashboard com indicadores e eventos recentes;
- Consulta e criação demonstrativa de lotes;
- Formulário de registo de eventos com validação básica;
- Pré-visualização e validação simples de CSV;
- Associação demonstrativa de documentos com cálculo SHA-256;
- Consulta e filtros de alertas.

## Importante: ainda não está ligado à base de dados

Os dados são mantidos em memória em `tracefood/services/demo_service.py`. Ao fechar a aplicação, as alterações desaparecem. Não existe ainda autenticação real, controlo de permissões no SQL Server, BookLedger ou persistência.

O objetivo é poderes desenvolver a interface e testar o fluxo antes de integrares o SQL Server.

## Como integrar o SQL Server mais tarde

1. Instalar o Microsoft ODBC Driver 18 for SQL Server.
2. Instalar `pyodbc`:

   ```bash
   pip install pyodbc
   ```

3. Criar `tracefood/config/database.py` com a ligação à vossa base de dados.
4. Criar repositories para chamar as stored procedures e consultar as views.
5. Substituir gradualmente os métodos de `DemoService` por chamadas aos repositories.
6. Manter a interface (`tracefood/ui`) independente do SQL.

Sugestão de organização futura:

```text
tracefood/
  config/
    database.py
  repositories/
    auth_repository.py
    lot_repository.py
    event_repository.py
    document_repository.py
    alert_repository.py
  services/
    auth_service.py
    lot_service.py
    event_service.py
    csv_service.py
  ui/
    ...
```

## CSV esperado pela demonstração

Colunas obrigatórias:
- `codigo_lote`
- `tipo_evento`
- `data_hora`
- `localizacao`

Coluna opcional:
- `temperatura`

A validação é apenas demonstrativa. A validação definitiva deve corresponder ao esquema e às regras do vosso SQL Server. Na versão final, cada evento importado deve ser registado pela stored procedure que também sela o bloco BookLedger.

## Próximos passos recomendados

1. Confirmar os nomes e tipos das tabelas reais.
2. Implementar autenticação real e obter o `id_utilizador` e `id_empresa` da sessão.
3. Ligar consulta/criação de lotes.
4. Ligar registo de eventos à stored procedure transacional.
5. Ligar documentos, importação CSV e alertas.
6. Testar permissões e os cenários obrigatórios do enunciado.
