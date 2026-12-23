import tkinter as tk
from tkinter import ttk, messagebox
from tracefood.services.auth_service import AuthService 

class LoginView(ttk.Frame):
    def __init__(self, parent, on_login):
        super().__init__(parent, padding=30)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.auth_service = AuthService()
        self.on_login = on_login

        panel = ttk.Frame(self, padding=34, style="Card.TFrame")
        panel.grid(row=0, column=0)
        panel.columnconfigure(0, weight=1)

        ttk.Label(panel, text="TRACEFOOD", font=("Segoe UI", 11, "bold"),
                  foreground="#2563eb", background="#ffffff").grid(row=0, column=0, sticky="w")
        ttk.Label(panel, text="Bem-vindo de volta", font=("Segoe UI", 23, "bold"),
                  background="#ffffff", foreground="#172033").grid(row=1, column=0, sticky="w", pady=(14, 4))
        ttk.Label(panel, text="Acede à área de gestão da cadeia de fornecimento.",
                  background="#ffffff", foreground="#64748b").grid(row=2, column=0, sticky="w", pady=(0, 24))

        ttk.Label(panel, text="Nome de utilizador", background="#ffffff").grid(row=3, column=0, sticky="w")
        self.username = ttk.Entry(panel, width=38)
        self.username.grid(row=4, column=0, sticky="ew", pady=(5, 14))
        self.username.insert(0, "operador")

        ttk.Label(panel, text="Palavra-passe", background="#ffffff").grid(row=5, column=0, sticky="w")
        self.password = ttk.Entry(panel, show="•", width=38)
        self.password.grid(row=6, column=0, sticky="ew", pady=(5, 18))
        self.password.insert(0, "demo123")
        self.password.bind("<Return>", lambda _e: self._submit())

        ttk.Button(panel, text="Entrar", style="Accent.TButton", command=self._submit).grid(row=7, column=0, sticky="ew")
        ttk.Label(panel, text="DEMO: operador / demo123", background="#ffffff",
                  foreground="#94a3b8", font=("Segoe UI", 8)).grid(row=8, column=0, sticky="w", pady=(18, 0))

    def _submit(self):
        user = self.auth_service.login_user(self.username.get(), self.password.get())
        if not user:
            messagebox.showerror("Autenticação", "Credenciais inválidas.")   
        else:
            self.on_login(user)
