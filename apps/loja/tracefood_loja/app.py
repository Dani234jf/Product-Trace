
import tkinter as tk
from tkinter import ttk, messagebox

from apps.loja.tracefood_loja.service import LojaService
from apps.loja.tracefood_loja.views import LojaView
from apps.loja.tracefood_loja.login_view import LoginView


class LojaApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TraceFood | Gestão de loja")
        self.root.geometry("1180x740")
        self.root.minsize(980, 620)

        self.service = LojaService()
        self.authenticated_user = None

        self.configure_styles()
        self.show_login()

    def configure_styles(self):
        style = ttk.Style(self.root)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background="#f4f6fa")
        style.configure(
            "TLabel",
            background="#f4f6fa",
            foreground="#172033",
            font=("Segoe UI", 10)
        )
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", foreground="#64748b")
        style.configure("Card.TFrame", background="white")
        style.configure(
            "CardTitle.TLabel",
            background="white",
            foreground="#64748b"
        )
        style.configure(
            "CardValue.TLabel",
            background="white",
            font=("Segoe UI", 20, "bold")
        )
        style.configure(
            "Treeview",
            rowheight=31,
            font=("Segoe UI", 9),
            background="white",
            fieldbackground="white"
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background="#e9eef6"
        )
        style.map(
            "Treeview",
            background=[("selected", "#dbeafe")],
            foreground=[("selected", "#172033")]
        )
        style.configure("TButton", padding=(9, 6))
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)
        style.configure(
            "Accent.TButton",
            background="#2563eb",
            foreground="white"
        )

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def show_login(self):
        self.authenticated_user = None
        self.clear()

        LoginView(self.root, self.on_login).pack(
            fill="both",
            expand=True
        )

    def on_login(self, user):
        self.authenticated_user = user

        # Validar perfil
        if user.get("perfil") != "GestorLoja":
            messagebox.showerror(
                "Acesso negado",
                "Não tens permissões para aceder à gestão de loja."
            )
            self.show_login()
            return

        # Validar associação à loja
        if user.get("idl") is None:
            messagebox.showerror(
                "Acesso inválido",
                "Este utilizador não está associado a nenhuma loja."
            )
            self.show_login()
            return

        self.choose_context()

    def choose_context(self):
        self.clear()

        user = self.authenticated_user

        if not user or user.get("perfil") != "GestorLoja":
            self.show_login()
            return

        panel = ttk.Frame(self.root, padding=32)
        panel.pack(expand=True)

        ttk.Label(
            panel,
            text="TRACEFOOD",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            panel,
            text="Gestão de loja",
            style="Title.TLabel"
        ).pack(anchor="w", pady=(8, 4))

        ttk.Label(
            panel,
            text=f"Bem-vindo, {user['name']}",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(0, 18))

        
        try:
            contexts = self.service.contexts(user["idu"])

            context = contexts[0] if contexts else None

        except Exception as exc:
            messagebox.showerror(
                "Erro",
                f"Não foi possível carregar a loja:\n{exc}"
            )
            self.show_login()
            return


        if context is None:
            ttk.Label(
                panel,
                text="Não foi encontrado um contexto para a tua loja."
            ).pack(anchor="w")

            ttk.Button(
                panel,
                text="Terminar sessão",
                command=self.show_login
            ).pack(anchor="w", pady=10)

            return

        ttk.Label(
            panel,
            text=f"Loja: {context['codigo']} · {context['cidade']}"
        ).pack(anchor="w", pady=(0, 15))

        def open_store():
            self.clear()

            LojaView(
                self.root,
                self.service,
                context,
                self.choose_context
            ).pack(fill="both", expand=True)

        ttk.Button(
            panel,
            text="Abrir loja",
            command=open_store
        ).pack(fill="x", pady=12)

        ttk.Button(
            panel,
            text="Terminar sessão",
            command=self.show_login
        ).pack(fill="x")

    def run(self):
        self.root.mainloop()
