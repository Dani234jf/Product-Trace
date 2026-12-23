from argon2 import PasswordHasher
from tracefood.repositories.database import get_connection

class AuthService:
    def __init__(self):
        self.hasher = PasswordHasher()
    
    def verify_password(self, password, hashed):
        try:
            return self.hasher.verify(hashed, password)
        except:
            return False
    def login_user(self, username, password):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT idu, username, password_hash, perfil, utilizador.ide, idl, nome AS company
                FROM utilizador                
                INNER JOIN Empresa
                    ON Empresa.ide = utilizador.ide
                WHERE username = ?
                """,
                (username,)
            )

            user = cursor.fetchone()

            if user is None:
                return None

            if not self.verify_password(password, user[2]):
                return None

            return {
                "idu": user[0],
                "name": user[1],
                "perfil": user[3],
                "ide": user[4],
                "idl": user[5],
                "company": user[6]
            }