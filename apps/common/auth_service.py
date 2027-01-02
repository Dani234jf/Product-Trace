from argon2 import PasswordHasher
from apps.common.database import get_connection


class AuthService:
    def __init__(self):
        self.hasher = PasswordHasher()

    def verify_password(self, password, hashed):
        try:
            return self.hasher.verify(hashed, password)
        except Exception:
            return False

    def login_user(self, username, password):
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT
                    u.idu,
                    u.username,
                    u.password_hash,
                    u.perfil,
                    u.ide,
                    u.idl,
                    e.nome AS company
                FROM UTILIZADOR u
                LEFT JOIN EMPRESA e
                    ON e.ide = u.ide
                WHERE u.username = ?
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
