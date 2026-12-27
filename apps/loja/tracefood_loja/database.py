import os


def connect():
    import pyodbc

    connection_string = os.environ.get(
        "PRODUCTTRACE_CONNECTION_STRING",
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost;DATABASE=ProductTrace;Trusted_Connection=yes;",
    )
    return pyodbc.connect(connection_string, timeout=8)
