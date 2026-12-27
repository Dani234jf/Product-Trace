import tkinter as tk
from tkinter import ttk, messagebox

from .service import LojaService
from .views import LojaView


class LojaApp:
    def __init__(self, demo=False, csv_dir=None):
        self.root = tk.Tk()
        self.root.title("TraceFood | Gestão de loja")
        self.root.geometry("1180x740")
        self.root.minsize(980, 620)
        self.csv_dir = csv_dir
        self.service = LojaService()
        self.demo = False
        if demo:
            self.use_demo()
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f4f6fa")
        style.configure("TLabel", background="#f4f6fa", foreground="#172033", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Subtitle.TLabel", foreground="#64748b")
        style.configure("Card.TFrame", background="white")
        style.configure("CardTitle.TLabel", background="white", foreground="#64748b")
        style.configure("CardValue.TLabel", background="white", font=("Segoe UI", 20, "bold"))
        style.configure("Treeview", rowheight=31, font=("Segoe UI", 9), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e9eef6")
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#172033")])
        style.configure("TButton", padding=(9, 6))
        style.configure("TEntry", padding=6)
        style.configure("TCombobox", padding=5)
        self.choose_context()

    def use_demo(self):
        from .demo_service import DemoService

        self.service = DemoService(self.csv_dir)
        self.demo = True
        self.root.title("TraceFood | Gestão de loja · Demonstração")

    def clear(self):
        for child in self.root.winfo_children():
            child.destroy()

    def choose_context(self):
        self.clear()
        panel = ttk.Frame(self.root, padding=32)
        panel.pack(expand=True)
        ttk.Label(panel, text="TRACEFOOD", style="Subtitle.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Gestão de loja", style="Title.TLabel").pack(anchor="w", pady=(8, 4))
        ttk.Label(panel, text="Dados temporários em memória." if self.demo else "Seleciona o contexto da loja.",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(0, 18))
        try:
            contexts = self.service.contexts()
        except Exception as exc:
            ttk.Label(panel, text="Não foi possível ligar ao SQL Server.").pack(anchor="w")
            ttk.Button(panel, text="Tentar novamente", command=self.choose_context).pack(anchor="w", pady=10)
            ttk.Label(panel, text=str(exc), wraplength=500, style="Subtitle.TLabel").pack(anchor="w")
            ttk.Button(panel, text="Usar dados temporários", command=self.start_demo).pack(anchor="w", pady=10)
            return
        if not contexts:
            ttk.Label(panel, text="Não existem gestores associados a lojas na base de dados.").pack()
            ttk.Button(panel, text="Atualizar", command=self.choose_context).pack(pady=10)
            if not self.demo:
                ttk.Button(panel, text="Usar dados temporários", command=self.start_demo).pack(pady=10)
            return
        labels = [f"{c['codigo']} · {c['cidade']} · {c['username']}" for c in contexts]
        choice = ttk.Combobox(panel, values=labels, state="readonly", width=45)
        choice.current(0)
        choice.pack(fill="x")

        def open_store():
            context = contexts[choice.current()]
            self.clear()
            LojaView(self.root, self.service, context, self.choose_context).pack(fill="both", expand=True)

        ttk.Button(panel, text="Abrir loja", command=open_store).pack(fill="x", pady=12)
        if not self.demo:
            ttk.Button(panel, text="Usar dados temporários", command=self.start_demo).pack(fill="x", pady=(0, 10))
        ttk.Label(panel, text="Seleção local para demonstração.", style="Subtitle.TLabel").pack(anchor="w")

    def start_demo(self):
        try:
            self.use_demo()
        except (OSError, ValueError, KeyError) as exc:
            messagebox.showerror("Dados temporários", str(exc), parent=self.root)
            return
        self.choose_context()

    def run(self):
        self.root.mainloop()
