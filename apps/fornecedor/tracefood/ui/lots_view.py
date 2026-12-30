import tkinter as tk
from tkinter import ttk, messagebox
from apps.fornecedor.tracefood.ui.common import page_heading, make_table, clear_table


class LotsView(ttk.Frame):
    def __init__(self, parent, service, user):
        super().__init__(parent)
        self.service = service
        self.user = user
        page_heading(self, "Gestão de lotes", "Consulta os lotes da tua empresa ou cria um novo.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text="+ Criar lote", command=self.open_create).pack(side="left")
        ttk.Label(bar, text="Pesquisar código:").pack(side="left", padx=(24, 8))
        self.search = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.search, width=30)
        entry.pack(side="left")
        entry.bind("<KeyRelease>", lambda _e: self.refresh())
        self.tree = make_table(self, ("code", "product", "ean", "production", "expiry", "quantity", "status"),
                               ("Código", "Produto", "EAN", "Produção", "Validade", "Quantidade", "Estado"))
        self.refresh()

    def refresh(self):
        clear_table(self.tree)
        query = self.search.get().lower()

        for lot in self.service.get_lots(self.user):
            if query in lot["codigo"].lower():
                self.tree.insert(
                    "",
                    "end",
                    values=(
                        lot["codigo"],
                        lot["nome"],
                        lot["ean"],
                        lot["dataProducao"],
                        lot["dataValidade"],
                        lot["quantInicial"],
                        lot["estado"]
                    )
                )
    
    def open_create(self):
        win = tk.Toplevel(self)
        win.title("Criar lote")
        win.geometry("440x520")
        win.transient(self.winfo_toplevel())
        fields = [
            ("Código do lote", "code"),
            ("EAN do produto", "ean"),
            ("Data de produção (AAAA-MM-DD)", "production"),
            ("Data de validade (AAAA-MM-DD)", "expiry"),
            ("Quantidade", "quantity"),
            ("País de origem", "country")
        ]
        entries = {}
        body = ttk.Frame(win, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Novo lote", font=("Segoe UI", 17, "bold")).pack(anchor="w", pady=(0, 15))
        for label, key in fields:
            ttk.Label(body, text=label).pack(anchor="w")
            ent = ttk.Entry(body)
            ent.pack(fill="x", pady=(3, 10))
            entries[key] = ent

        def save():
            data = {k: e.get().strip() for k, e in entries.items()}

            if not all(data.values()):
                messagebox.showwarning(
                    "Dados em falta",
                    "Preenche todos os campos.",
                    parent=win
                )
                return

            try:
                if not data["ean"].isdigit():
                    raise ValueError("O EAN tem de conter apenas números.")

                data["quantity"] = float(data["quantity"].replace(",", "."))

                if data["quantity"] <= 0:
                    raise ValueError("A quantidade tem de ser superior a zero.")

                lot = self.service.add_lot(data, self.user)

                if lot is None:
                    raise RuntimeError("A base de dados não confirmou a criação do lote.")

            except ValueError as exc:
                messagebox.showerror("Dados inválidos", str(exc), parent=win)
                return

            except Exception as exc:
                messagebox.showerror("Erro ao criar lote", str(exc), parent=win)
                return

            self.refresh()
            win.destroy()

            messagebox.showinfo(
                "Lote criado",
                f"O lote {lot['codigo']} foi registado com sucesso!"
            )
        ttk.Button(body, text="Criar lote", command=save).pack(fill="x", pady=(8, 0))
