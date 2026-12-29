def connect():
    import pyodbc

    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost\\SQLEXPRESS;DATABASE=ProductTrace;Trusted_Connection=yes;"
        "TrustServerCertificate=yes;",
        timeout=8,
    )