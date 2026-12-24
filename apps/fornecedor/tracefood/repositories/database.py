import pyodbc

def get_connection():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost;"
        "DATABASE=ProductTrace;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )