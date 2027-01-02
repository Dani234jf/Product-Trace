import tkinter as tk
from tkinter import ttk

from apps.fornecedor.tracefood.ui.dashboard_view import DashboardView
from apps.fornecedor.tracefood.ui.lots_view import LotsView
from apps.fornecedor.tracefood.ui.events_view import EventsView
from apps.fornecedor.tracefood.ui.import_view import ImportView
from apps.fornecedor.tracefood.ui.alerts_view import AlertsView
from apps.fornecedor.tracefood.ui.documents_view import DocumentsView


class MainView(ttk.Frame):
    def __init__(self, parent, service, user, on_logout):
        super().__init__(parent)
        self.service, self.user = service, user
        self.on_logout = on_logout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = tk.Frame(self, bg="#172033", width=220)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        tk.Label(sidebar, text="TRACEFOOD", bg="#172033", fg="#ffffff",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=22, pady=(25, 4))
        tk.Label(sidebar, text="GESTÃO DA CADEIA", bg="#172033", fg="#94a3b8",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 28))

        self.content = ttk.Frame(self, padding=(28, 24))
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        pages = [
            ("Dashboard", DashboardView),
            ("Lotes", LotsView),
            ("Eventos", EventsView),
            ("Importar CSV", ImportView),
            ("Documentos", DocumentsView),
            ("Alertas", AlertsView),
        ]
        self.pages = {}
        for label, page_cls in pages:
            tk.Button(sidebar, text="  " + label, anchor="w", relief="flat", bd=0,
                      bg="#172033", fg="#dbe4f0", activebackground="#26344d",
                      activeforeground="#ffffff", font=("Segoe UI", 10),
                      padx=18, pady=11, cursor="hand2",
                      command=lambda c=page_cls: self.show_page(c)).pack(fill="x", padx=10, pady=2)

        tk.Frame(sidebar, bg="#334155", height=1).pack(fill="x", padx=18, pady=(22, 12))
        tk.Label(sidebar, text=user["name"], bg="#172033", fg="#ffffff",
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20)
        tk.Label(sidebar, text=user["company"], bg="#172033", fg="#94a3b8",
                 font=("Segoe UI", 8), wraplength=175).pack(anchor="w", padx=20, pady=(3, 10))
        tk.Button(sidebar, text="Terminar sessão", anchor="w", relief="flat", bd=0,
                  bg="#172033", fg="#fca5a5", activebackground="#26344d",
                  font=("Segoe UI", 9), padx=18, pady=9,
                  command=self.on_logout).pack(fill="x", padx=10)

        self.show_page(DashboardView)

    def show_page(self, page_cls):
        for child in self.content.winfo_children():
            child.destroy()
        page = page_cls(self.content, self.service, self.user)
        page.grid(row=0, column=0, sticky="nsew")
