import tkinter as tk
from tkinter import ttk

from apps.fornecedor.tracefood.services.db_service import DBService
from apps.fornecedor.tracefood.ui.login_view import LoginView
from apps.fornecedor.tracefood.ui.main_view import MainView


class TraceFoodApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TraceFood | Rastreabilidade")
        self.root.geometry("1180x740")
        self.root.minsize(980, 620)
        self._configure_style()
        self.service = DBService()
        self.show_login()

    def _configure_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f4f6fa")
        style.configure("TLabel", background="#f4f6fa", foreground="#172033", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"), foreground="#172033")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground="#64748b")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#64748b", font=("Segoe UI", 9))
        style.configure("CardValue.TLabel", background="#ffffff", foreground="#172033", font=("Segoe UI", 22, "bold"))
        style.configure("Treeview", rowheight=31, font=("Segoe UI", 9), background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e9eef6")
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#172033")])
        style.configure("Accent.TButton", font=("Segoe UI", 9, "bold"), padding=(12, 8))
        style.configure("TButton", padding=(9, 6))
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)

    def show_login(self):
        for child in self.root.winfo_children():
            child.destroy()
        LoginView(self.root, self.show_mainView).pack(fill="both", expand=True)

    def show_mainView(self, user):        
        for child in self.root.winfo_children():
            child.destroy()
        MainView(self.root, self.service, user, self.show_login).pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()
