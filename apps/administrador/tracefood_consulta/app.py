import tkinter as tk
from tkinter import ttk, messagebox

from apps.administrador.tracefood_consulta.repository import SqlRepository
from apps.loja.tracefood_loja.login_view import LoginView


def grid_table(parent, columns, headings, height=10):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True, pady=8)

    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for column, heading in zip(columns, headings):
        tree.heading(column, text=heading)
        tree.column(column, width=135, minwidth=75)

    y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)

    tree.grid(row=0, column=0, sticky="nsew")
    y.grid(row=0, column=1, sticky="ns")
    x.grid(row=1, column=0, sticky="ew")

    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    return tree


def fill(tree, rows, keys):
    tree.delete(*tree.get_children())
    for row in rows:
        tree.insert(
            "", "end",
            values=tuple("" if row.get(key) is None else row[key] for key in keys)
        )


class ConsultaApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("TraceFood | Consumidor e administração")
        self.root.geometry("1180x740")
        self.root.minsize(980, 620)

        self.repo = None
        self._configure_style()

        LoginView(self.root, self.on_login).pack(fill="both", expand=True)

    def _configure_style(self):
        style = ttk.Style(self.root)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background="#f4f6fa")
        style.configure(
            "TLabel", background="#f4f6fa",
            foreground="#172033", font=("Segoe UI", 10)
        )
        style.configure("Title.TLabel", font=("Segoe UI", 22, "bold"))
        style.configure("Sub.TLabel", foreground="#64748b")
        style.configure("Card.TFrame", background="white")
        style.configure(
            "Card.TLabel", background="white",
            font=("Segoe UI", 18, "bold")
        )
        style.configure(
            "CardTitle.TLabel", background="white",
            foreground="#64748b"
        )
        style.configure(
            "Treeview", rowheight=30, font=("Segoe UI", 9),
            background="white", fieldbackground="white"
        )
        style.configure(
            "Treeview.Heading", font=("Segoe UI", 9, "bold"),
            background="#e9eef6"
        )
        style.configure("TButton", padding=(9, 6))

    def on_login(self, user):
        try:
            self.repo = SqlRepository(user)
        except Exception as exc:
            self.repo = None
            messagebox.showerror(
                "Autenticação",
                f"Não foi possível iniciar a sessão:\n{exc}",
                parent=self.root
            )
            return

        for widget in self.root.winfo_children():
            widget.destroy()

        self.build_main()

    def build_main(self):
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        self.sidebar = tk.Frame(self.root, bg="#172033", width=220)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        tk.Label(
            self.sidebar, text="TRACEFOOD",
            bg="#172033", fg="white",
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", padx=22, pady=(25, 4))

        tk.Label(
            self.sidebar, text="RASTREABILIDADE",
            bg="#172033", fg="#94a3b8",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=22, pady=(0, 28))

        pages = [("Pesquisar lote", self.search_page)]

        if self.repo.profile != "Consumidor":
            pages.append(("Estatísticas", self.stats_page))

        if self.repo.profile == "Administrador":
            pages.append(("Administração", self.admin_page))

        for label, page in pages:
            tk.Button(
                self.sidebar,
                text="  " + label,
                anchor="w",
                relief="flat",
                bd=0,
                bg="#172033",
                fg="#dbe4f0",
                activebackground="#26344d",
                activeforeground="white",
                font=("Segoe UI", 10),
                padx=18,
                pady=11,
                command=lambda p=page: self.navigate(p)
            ).pack(fill="x", padx=10, pady=2)

        self.content = ttk.Frame(self.root, padding=(28, 24))
        self.content.grid(row=0, column=1, sticky="nsew")

        self.navigate(self.search_page)

    def navigate(self, page):
        for child in self.content.winfo_children():
            child.destroy()

        try:
            page()
        except Exception as exc:
            messagebox.showerror(
                "Consulta indisponível", str(exc), parent=self.root
            )

    def heading(self, title, subtitle):
        ttk.Label(
            self.content, text=title, style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            self.content, text=subtitle, style="Sub.TLabel"
        ).pack(anchor="w", pady=(4, 16))

    def search_page(self):
        self.heading(
            "Rastreabilidade",
            "Pesquisa pelo código do lote ou pelo EAN do produto."
        )

        bar = ttk.Frame(self.content)
        bar.pack(fill="x")

        term = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=term, width=35)
        entry.pack(side="left", padx=(0, 8))

        results = []

        tree = grid_table(
            self.content,
            ("code", "ean", "product", "expiry", "state"),
            ("Lote", "EAN", "Produto", "Validade", "Estado"),
            7
        )

        status = ttk.Label(
            self.content,
            text="Introduz um código para pesquisar.",
            style="Sub.TLabel"
        )
        status.pack(anchor="w")

        def search():
            try:
                results[:] = self.repo.search(term.get())
                fill(
                    tree, results,
                    ("codigo", "EAN", "nome", "dataValidade", "estado")
                )
                status.configure(
                    text=f"{len(results)} resultado(s). "
                         "Seleciona um lote para ver o percurso."
                )
            except Exception as exc:
                messagebox.showerror("Pesquisa", str(exc), parent=self.root)

        def details(*_):
            selection = tree.selection()
            if selection:
                index = tree.index(selection[0])
                self.show_lot(results[index]["idl"])

        ttk.Button(bar, text="Pesquisar", command=search).pack(side="left")
        ttk.Button(
            bar, text="Ver percurso", command=details
        ).pack(side="left", padx=8)

        entry.bind("<Return>", lambda _: search())
        tree.bind("<Double-1>", details)
        entry.focus_set()

    def show_lot(self, lot_id):
        try:
            lot = self.repo.lot(lot_id)
            if not lot:
                raise ValueError("Lote indisponível.")

            events = self.repo.timeline(lot_id)
            docs = self.repo.documents(lot_id)
            certs = self.repo.certificates(lot_id)

        except Exception as exc:
            messagebox.showerror("Percurso", str(exc), parent=self.root)
            return

        win = tk.Toplevel(self.root)
        win.title("Percurso · " + lot["codigo"])
        win.geometry("980x620")

        body = ttk.Frame(win, padding=22)
        body.pack(fill="both", expand=True)

        ttk.Label(
            body, text=lot["nome"], style="Title.TLabel"
        ).pack(anchor="w")

        ttk.Label(
            body,
            text=f"{lot['codigo']} · EAN {lot['EAN']} · {lot['estado']}",
            style="Sub.TLabel"
        ).pack(anchor="w", pady=(4, 8))

        ttk.Label(
            body,
            text=f"Origem {lot['paisOrigem']} · Produção "
                 f"{lot['dataProducao']} · Validade {lot['dataValidade']}"
        ).pack(anchor="w")

        ttk.Label(
            body, text=f"Empresa do lote · {lot['empresa']}"
        ).pack(anchor="w")

        ttk.Label(
            body,
            text=f"Conservação {lot['conservacao']} · "
                 f"{lot['tempMin']} a {lot['tempMax']} °C"
        ).pack(anchor="w", pady=(4, 12))

        tabs = ttk.Notebook(body)
        tabs.pack(fill="both", expand=True)

        for title, rows, keys, labels in [
            (
                "Percurso", events,
                ("ordem", "dataHora", "tipo", "localizacao", "empresa", "temperatura"),
                ("Ordem", "Data e hora", "Evento", "Localização", "Empresa", "Temperatura")
            ),
            (
                "Certificações", certs,
                ("empresa", "nome", "organismoEmissor", "numero", "dataValidade"),
                ("Empresa", "Certificação", "Organismo", "Número", "Validade")
            ),
            (
                "Documentos", docs,
                ("ordem", "tipo", "referencia", "dataEmissao", "entidadeEmissora"),
                ("Evento", "Tipo", "Referência", "Emissão", "Emissor")
            )
        ]:
            page = ttk.Frame(tabs, padding=8)
            tabs.add(page, text=title)
            fill(grid_table(page, keys, labels), rows, keys)

    def stats_page(self):
        self.heading(
            "Estatísticas",
            "Indicadores e evolução dos dados acessíveis à tua conta."
        )

        summary, suppliers, temperatures = self.repo.statistics()

        cards = ttk.Frame(self.content)
        cards.pack(fill="x", pady=(0, 12))

        for i, (label, key) in enumerate([
            ("Lotes", "lotes"),
            ("Alertas graves ativos", "graves"),
            ("Validade < 7 dias", "validade"),
            ("Transporte > 48 h", "transporte")
        ]):
            card = ttk.Frame(cards, style="Card.TFrame", padding=14)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 8))
            cards.columnconfigure(i, weight=1)

            ttk.Label(
                card, text=label, style="CardTitle.TLabel"
            ).pack(anchor="w")

            ttk.Label(
                card, text=str(summary[key]), style="Card.TLabel"
            ).pack(anchor="w", pady=(4, 0))

        tabs = ttk.Notebook(self.content)
        tabs.pack(fill="both", expand=True)

        suppliers_page = ttk.Frame(tabs, padding=8)
        tabs.add(suppliers_page, text="Produção no último mês")

        tree = grid_table(
            suppliers_page,
            ("empresa", "pais", "lotes"),
            ("Empresa", "País de origem", "Lotes")
        )
        fill(tree, suppliers, ("empresa", "pais", "lotes"))

        stores_page = ttk.Frame(tabs, padding=8)
        tabs.add(stores_page, text="Vendas por loja")

        keys = ("codigo", "cidade", "vendas", "receita")
        fill(
            grid_table(
                stores_page, keys,
                ("Loja", "Cidade", "Vendas", "Receita (€)")
            ),
            self.repo.store_sales(),
            keys
        )

        chart_page = ttk.Frame(tabs, padding=12)
        tabs.add(chart_page, text="Temperaturas")

        ttk.Label(
            chart_page,
            text="Leituras fora do intervalo do produto por mês",
            style="Sub.TLabel"
        ).pack(anchor="w")

        try:
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        except ImportError:
            pass
        else:
            figure = Figure(figsize=(7, 3), dpi=100, tight_layout=True)
            axes = figure.add_subplot(111)

            if temperatures:
                axes.bar(
                    [f"{r['ano']}-{r['mes']:02d}" for r in temperatures],
                    [r["total"] for r in temperatures],
                    color="#3977bb"
                )
                axes.tick_params(axis="x", labelrotation=45)
            else:
                axes.text(
                    0.5, 0.5, "Sem leituras fora do intervalo.",
                    ha="center", va="center",
                    transform=axes.transAxes
                )

            axes.set_ylabel("Leituras")

            canvas = FigureCanvasTkAgg(figure, master=chart_page)
            canvas.draw()
            canvas.get_tk_widget().pack(
                fill="both", expand=True, pady=8
            )
            return

        chart = tk.Canvas(
            chart_page, background="white",
            highlightthickness=0, height=240
        )
        chart.pack(fill="both", expand=True, pady=8)

        def draw(_event=None):
            chart.delete("all")

            if not temperatures:
                chart.create_text(
                    15, 20, anchor="w",
                    text="Sem leituras fora do intervalo."
                )
                return

            width = max(chart.winfo_width(), 200)
            height = max(chart.winfo_height(), 140)
            maximum = max(r["total"] for r in temperatures)
            step = (width - 30) / len(temperatures)

            for i, r in enumerate(temperatures):
                left = 15 + i * step
                top = height - 35 - (
                    (height - 65) * r["total"] / maximum
                )

                chart.create_rectangle(
                    left + 3, top, left + step - 3, height - 35,
                    fill="#3977bb", outline=""
                )
                chart.create_text(
                    left + step / 2, top - 8,
                    text=str(r["total"])
                )
                chart.create_text(
                    left + step / 2, height - 19,
                    text=f"{r['ano']}-{r['mes']:02d}"
                )

        chart.bind("<Configure>", draw)

    def run(self):
        self.root.mainloop()


    def admin_page(self):
        if self.repo.profile != "Administrador":
            raise PermissionError("Acesso reservado ao administrador.")

        self.heading(
            "Administração",
            "Gestão e controlo da integridade dos registos da plataforma."
        )

        tabs = ttk.Notebook(self.content)
        tabs.pack(fill="both", expand=True)

        # =========================
        # PAINEL GERAL
        # =========================

        overview_page = ttk.Frame(tabs, padding=12)
        tabs.add(overview_page, text="Visão geral")

        overview = self.repo.admin_overview()

        cards = ttk.Frame(overview_page)
        cards.pack(fill="x")

        metrics = [
            ("Utilizadores", "utilizadores"),
            ("Empresas", "empresas"),
            ("Lojas", "lojas"),
            ("Lotes", "lotes"),
            ("Eventos", "eventos"),
            ("Blocos BookLedger", "blocos"),
            ("Registos inválidos", "invalidacoes")
        ]

        for i, (label, key) in enumerate(metrics):
            card = ttk.Frame(cards, style="Card.TFrame", padding=12)
            card.grid(
                row=i // 4,
                column=i % 4,
                sticky="ew",
                padx=5,
                pady=5
            )
            cards.columnconfigure(i % 4, weight=1)

            ttk.Label(
                card, text=label, style="CardTitle.TLabel"
            ).pack(anchor="w")

            ttk.Label(
                card, text=str(overview[key]), style="Card.TLabel"
            ).pack(anchor="w", pady=(5, 0))

        # =========================
        # UTILIZADORES
        # =========================

        users_page = ttk.Frame(tabs, padding=10)
        tabs.add(users_page, text="Utilizadores")

        user_keys = (
            "idu", "username", "perfil",
            "notificacao", "empresa", "loja"
        )

        users_tree = grid_table(
            users_page,
            user_keys,
            ("ID", "Utilizador", "Perfil",
             "Notificações", "Empresa", "Loja")
        )

        fill(
            users_tree,
            self.repo.admin_users(),
            user_keys
        )

        # =========================
        # INTEGRIDADE BOOKLEDGER
        # =========================

        integrity_page = ttk.Frame(tabs, padding=10)
        tabs.add(integrity_page, text="Integridade")

        ttk.Label(
            integrity_page,
            text="Validação criptográfica das cadeias de cada lote.",
            style="Sub.TLabel"
        ).pack(anchor="w", pady=(0, 8))

        actions = ttk.Frame(integrity_page)
        actions.pack(fill="x")

        results_tree = grid_table(
            integrity_page,
            ("codigo", "resultado", "descricao"),
            ("Lote", "Resultado", "Descrição"),
            12
        )

        def validate_all():
            if not messagebox.askyesno(
                "Validar BookLedger",
                "Pretendes validar todas as cadeias de lotes?",
                parent=self.root
            ):
                return

            try:
                results = self.repo.validate_all_lots()

                fill(
                    results_tree,
                    results,
                    ("codigo", "resultado", "descricao")
                )

                valid = sum(
                    row["resultado"] == "Valida"
                    for row in results
                )
                invalid = len(results) - valid

                messagebox.showinfo(
                    "Validação concluída",
                    f"Lotes analisados: {len(results)}\n"
                    f"Cadeias válidas: {valid}\n"
                    f"Cadeias inválidas: {invalid}",
                    parent=self.root
                )

            except Exception as exc:
                messagebox.showerror(
                    "Erro de validação",
                    str(exc),
                    parent=self.root
                )

        ttk.Button(
            actions,
            text="Validar todas as cadeias",
            command=validate_all
        ).pack(side="left")

        # =========================
        # HISTÓRICO DE AUDITORIA
        # =========================

        audit_page = ttk.Frame(tabs, padding=10)
        tabs.add(audit_page, text="Auditoria")

        audit_keys = (
            "ida", "data_hora", "resultado",
            "descricao", "username", "codigo", "idb"
        )

        audit_tree = grid_table(
            audit_page,
            audit_keys,
            ("ID", "Data", "Resultado",
             "Descrição", "Administrador", "Lote", "Bloco"),
            12
        )

        def refresh_audit():
            try:
                fill(
                    audit_tree,
                    self.repo.admin_audit_logs(),
                    audit_keys
                )
            except Exception as exc:
                messagebox.showerror(
                    "Auditoria",
                    str(exc),
                    parent=self.root
                )

        ttk.Button(
            audit_page,
            text="Atualizar histórico",
            command=refresh_audit
        ).pack(anchor="e", pady=(0, 6))

        refresh_audit()