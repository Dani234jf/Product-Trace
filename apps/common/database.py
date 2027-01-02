
import os
import pyodbc


# Servidor escolhido durante a execução atual.
# None = ainda não foi testado.
_selected_server = None


def get_connection():
    global _selected_server

    # --------------------------------------------------
    # 1. PRIMEIRA EXECUÇÃO: testar servidor remoto
    # --------------------------------------------------

    if _selected_server is None:
        remote_password = os.getenv("DB_REMOTE_PASSWORD")

        if remote_password:
            remote_connection = (
                "DRIVER={ODBC Driver 18 for SQL Server};"
                "SERVER=tcp:192.168.100.14,1433;"
                "DATABASE=BD_PL6_01;"
                "UID=User_BD_PL6_01;"
                f"PWD={remote_password};"
                "Encrypt=yes;"
                "TrustServerCertificate=yes;"
                "Connection Timeout=5;"
            )

            try:
                connection = pyodbc.connect(remote_connection, timeout=5)

                _selected_server = "remote"
                print("[DB] Servidor selecionado: UBI.")
                return connection

            except pyodbc.Error as error:
                print(f"[DB] UBI indisponível: {error}")

        else:
            print("[DB] Password remota não configurada.")

        _selected_server = "local"
        print("[DB] Servidor selecionado: LOCAL.")

    # --------------------------------------------------
    # 2. UTILIZAR SERVIDOR JÁ SELECIONADO
    # --------------------------------------------------

    if _selected_server == "remote":
        connection_string = (
            "DRIVER={ODBC Driver 18 for SQL Server};"
            "SERVER=tcp:192.168.100.14,1433;"
            "DATABASE=BD_PL6_01;"
            "UID=User_BD_PL6_01;"
            f"PWD={os.getenv('DB_REMOTE_PASSWORD', '')};"
            "Encrypt=yes;"
            "TrustServerCertificate=yes;"
            "Connection Timeout=5;"
        )

    else:
        connection_string = (
            "DRIVER={ODBC Driver 18 for SQL Server};"
            "SERVER=localhost;"
            "DATABASE=ProductTrace;"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
            "Connection Timeout=5;"
        )

    try:
        return pyodbc.connect(connection_string, timeout=5)

    except pyodbc.Error as error:
        raise ConnectionError(
            f"Não foi possível ligar ao servidor {_selected_server}."
        ) from error
