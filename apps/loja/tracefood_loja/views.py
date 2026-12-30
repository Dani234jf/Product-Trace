"""Ecrãs de navegação, stock, receções, vendas e alertas da loja."""

import tkinter as tk
from tkinter import ttk, messagebox


def table(parent, columns, headings):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True, pady=(8, 0))
    tree = ttk.Treeview(frame, columns=columns, show="headings")
    for column, heading in zip(columns, headings):
        tree.heading(column, text=heading)
        tree.column(column, width=125, minwidth=75)
    vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    return tree


def heading(parent, title, subtitle):
    ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
    ttk.Label(parent, text=subtitle, style="Subtitle.TLabel").pack(anchor="w", pady=(4, 18))


class LojaView(ttk.Frame):
    def __init__(self, parent, service, context, on_exit):
        super().__init__(parent)
        self.service = service
        self.store = context["loja_id"]
        self.user = context["utilizador_id"]
        self.notifications = tk.BooleanVar(value=bool(context["notificacao"]))
        self.seen_alerts = set()
        self.timer = None
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        sidebar = tk.Frame(self, bg="#172033", width=220)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        tk.Label(sidebar, text="TRACEFOOD", bg="#172033", fg="white",
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=22, pady=(25, 4))
        tk.Label(sidebar, text="GESTÃO DE LOJA", bg="#172033", fg="#94a3b8",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 28))
        self.content = ttk.Frame(self, padding=(28, 24))
        self.content.grid(row=0, column=1, sticky="nsew")
        for label, page in [("Dashboard", self.dashboard), ("Existências", self.stock),
                            ("Receções", self.receipt), ("Vendas", self.sales),
                            ("Alertas", self.alerts)]:
            tk.Button(sidebar, text="  " + label, anchor="w", relief="flat", bd=0,
                      bg="#172033", fg="#dbe4f0", activebackground="#26344d",
                      activeforeground="white", font=("Segoe UI", 10), padx=18, pady=11,
                      command=lambda p=page: self.navigate(p)).pack(fill="x", padx=10, pady=2)
        tk.Frame(sidebar, bg="#334155", height=1).pack(fill="x", padx=18, pady=18)
        tk.Label(sidebar, text=context["codigo"] + " · " + context["cidade"],
                 bg="#172033", fg="white", wraplength=180).pack(anchor="w", padx=20)
        tk.Label(sidebar, text=context["username"], bg="#172033", fg="#94a3b8").pack(anchor="w", padx=20)
        tk.Button(sidebar, text="Mudar contexto", bg="#172033", fg="#fca5a5",
                  relief="flat", command=on_exit).pack(anchor="w", padx=16, pady=10)
        self.navigate(self.dashboard)
        self.poll()

    def destroy(self):
        if self.timer:
            self.after_cancel(self.timer)
        super().destroy()

    def navigate(self, page):
        for child in self.content.winfo_children():
            child.destroy()
        try:
            page()
        except Exception as exc:
            messagebox.showerror("Operação indisponível", str(exc), parent=self)

    def poll(self):
        try:
            high = {a["ida"] for a in self.service.alerts(self.store)
                    if a["prioridade"] == "Alta" and a["estado"] == "Ativo"}
            new = high - self.seen_alerts
            if new and self.notifications.get():
                messagebox.showwarning("Alertas de prioridade alta",
                                       f"Existem {len(new)} alertas de prioridade alta ativos.", parent=self)
            self.seen_alerts = high
        except Exception:
            pass  # A consulta será repetida no próximo intervalo.
        self.timer = self.after(60000, self.poll)

    def dashboard(self):
        heading(self.content, "Dashboard", "Resumo da atividade da loja.")
        stats = self.service.statistics(self.store)
        cards = ttk.Frame(self.content)
        cards.pack(fill="x", pady=(0, 18))
        for i, (label, value) in enumerate([
            ("Lotes recebidos", stats["lotes"]), ("Vendas", stats["vendas"]),
            ("Receita", f"{stats['receita']:.2f} €"), ("Alertas graves", stats["alertas_graves"])
        ]):
            card = ttk.Frame(cards, style="Card.TFrame", padding=14)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 8))
            cards.columnconfigure(i, weight=1)
            ttk.Label(card, text=label, style="CardTitle.TLabel").pack(anchor="w")
            ttk.Label(card, text=str(value), style="CardValue.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Label(self.content, text=f"Rede · alertas graves ativos: {stats['global_graves']}",
                  style="Subtitle.TLabel").pack(anchor="w", pady=(0, 15))
        ttk.Label(self.content, text="Vendas recentes", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tree = table(self.content, ("date", "lot", "qty", "total"),
                     ("Data e hora", "Lote", "Quantidade", "Total (€)"))
        for row in self.service.sales(self.store)[:10]:
            tree.insert("", "end", values=(row["data_hora"], row["codigo"], row["quantidade"], row["total"]))

    def stock(self):
        heading(self.content, "Existências", "Disponível = recebido menos vendido, por lote nesta loja.")
        bar = ttk.Frame(self.content)
        bar.pack(fill="x")
        ttk.Label(bar, text="Pesquisar lote ou produto").pack(side="left")
        search = tk.StringVar()
        ttk.Entry(bar, textvariable=search, width=30).pack(side="left", padx=8)
        tree = table(self.content, ("code", "product", "expiry", "state", "received", "sold", "available", "unit"),
                     ("Lote", "Produto", "Validade", "Estado", "Recebido", "Vendido", "Disponível", "Unidade"))
        rows = self.service.stock(self.store)

        def refresh(*_):
            tree.delete(*tree.get_children())
            term = search.get().casefold()
            for r in rows:
                if term in (r["codigo"] + " " + r["nome"]).casefold():
                    tree.insert("", "end", values=tuple(r[k] for k in (
                        "codigo", "nome", "dataValidade", "estado", "recebido", "vendido",
                        "disponivel", "unidadeVenda")))

        search.trace_add("write", refresh)
        refresh()

    def receipt(self):
        heading(self.content, "Receções", "Regista a entrada de um lote na loja.")
        ttk.Button(self.content, text="+ Registar receção", command=lambda: self.operation(False)).pack(anchor="w")
        tree = table(self.content, ("id", "date", "code", "product", "received", "unit"),
                     ("ID", "Data e hora", "Lote", "Produto", "Quantidade", "Unidade"))
        for r in self.service.receipts(self.store):
            tree.insert("", "end", values=tuple(r[k] for k in (
                "idr", "data_hora", "codigo", "nome", "quantidade", "unidadeVenda")))

    def sales(self):
        heading(self.content, "Vendas", "Regista vendas e consulta o histórico da loja.")
        ttk.Button(self.content, text="+ Registar venda", command=lambda: self.operation(True)).pack(anchor="w")
        tree = table(self.content, ("id", "date", "lot", "product", "qty", "price", "total"),
                     ("ID", "Data e hora", "Lote", "Produto", "Quantidade", "Preço (€)", "Total (€)"))
        for r in self.service.sales(self.store):
            tree.insert("", "end", values=tuple(r[k] for k in (
                "idv", "data_hora", "codigo", "nome", "quantidade", "preco_unitario", "total")))

    def operation(self, sale):
        try:
            lots = self.service.stock(self.store) if sale else self.service.lots(self.store)
            if sale:
                lots = [r for r in lots if r["estado"] == "Disponivel" and r["disponivel"] > 0]
            if not lots:
                messagebox.showinfo("Lotes", "Não existem lotes disponíveis para esta operação.", parent=self)
                return
        except Exception as exc:
            messagebox.showerror("Consulta", str(exc), parent=self)
            return
        win = tk.Toplevel(self)
        win.title("Registar venda" if sale else "Registar receção")
        win.transient(self.winfo_toplevel())
        win.resizable(False, False)
        body = ttk.Frame(win, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Lote").pack(anchor="w")
        choice = ttk.Combobox(body, state="readonly", width=48,
                              values=[f"{r['codigo']} · {r['nome']}" for r in lots])
        choice.current(0)
        choice.pack(fill="x", pady=(4, 12))
        ttk.Label(body, text="Quantidade").pack(anchor="w")
        qty = ttk.Entry(body)
        qty.pack(fill="x", pady=(4, 12))
        price = None
        if sale:
            ttk.Label(body, text="Preço unitário (€)").pack(anchor="w")
            price = ttk.Entry(body)
            price.pack(fill="x", pady=(4, 12))

        def save():
            try:
                lot = lots[choice.current()]["idl"]
                if sale:
                    self.service.sell(lot, self.store, self.user, qty.get(), price.get())
                else:
                    self.service.receive(lot, self.store, qty.get(), self.user)
            except Exception as exc:
                messagebox.showerror("Não foi possível registar", str(exc), parent=win)
                return
            win.destroy()
            self.navigate(self.sales if sale else self.receipt)
            messagebox.showinfo("Registo concluído", "Venda registada." if sale else "Receção registada.", parent=self)

        ttk.Button(body, text="Confirmar", command=save).pack(fill="x", pady=(4, 0))
        win.grab_set()

    def alerts(self):
        heading(self.content, "Alertas", "Consulta e resolução de alertas associados aos lotes recebidos.")
        bar = ttk.Frame(self.content)
        bar.pack(fill="x")
        priority = ttk.Combobox(bar, values=("Todas", "Alta", "Media", "Baixa"), state="readonly", width=10)
        priority.current(0)
        priority.pack(side="left", padx=(0, 8))
        level = ttk.Combobox(bar, values=("Todos", "1", "2", "3", "4"), state="readonly", width=8)
        level.current(0)
        level.pack(side="left", padx=(0, 8))

        def toggle():
            try:
                self.service.set_notifications(self.user, self.notifications.get())
            except Exception as exc:
                self.notifications.set(not self.notifications.get())
                messagebox.showerror("Notificações", str(exc), parent=self)

        ttk.Checkbutton(bar, text="Notificações", variable=self.notifications, command=toggle).pack(side="right")
        tree = table(self.content, ("lot", "date", "priority", "level", "reason", "state"),
                     ("Lote", "Data", "Prioridade", "Nível", "Motivo", "Estado"))

        def refresh(*_):
            tree.delete(*tree.get_children())
            try:
                for r in self.service.alerts(self.store):
                    if priority.get() != "Todas" and r["prioridade"] != priority.get():
                        continue
                    if level.get() != "Todos" and str(r["gravidade"]) != level.get():
                        continue
                    tree.insert("", "end", iid=str(r["ida"]), values=tuple(r[k] for k in (
                        "codigo", "data_hora", "prioridade", "gravidade", "motivo", "estado")))
            except Exception as exc:
                messagebox.showerror("Alertas", str(exc), parent=self)

        def resolve():
            selected = tree.selection()
            if not selected:
                messagebox.showinfo("Alertas", "Seleciona um alerta ativo.", parent=self)
                return
            if tree.item(selected[0], "values")[-1] != "Ativo":
                return
            if not messagebox.askyesno("Resolver alerta", "Confirmas a resolução deste alerta?", parent=self):
                return
            try:
                self.service.resolve_alert(int(selected[0]), self.store, self.user)
                refresh()
            except Exception as exc:
                messagebox.showerror("Resolução", str(exc), parent=self)

        ttk.Button(bar, text="Resolver selecionado", command=resolve).pack(side="left")
        priority.bind("<<ComboboxSelected>>", refresh)
        level.bind("<<ComboboxSelected>>", refresh)
        refresh()
