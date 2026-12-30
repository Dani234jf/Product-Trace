from tkinter import ttk
from apps.fornecedor.tracefood.ui.common import page_heading, make_table


class DashboardView(ttk.Frame):
    def __init__(self, parent, service, user):
        super().__init__(parent)

        page_heading(self, "Dashboard", f"Resumo da atividade de {user['company']}.")

        cards = ttk.Frame(self)
        cards.pack(fill="x", pady=(0, 22))

        lots = service.get_lots(user)
        events = service.get_events(user)
        alerts = service.get_alerts(user)

        values = [
            ("Lotes registados", len(lots)),
            ("Eventos registados", len(events)),
            ("Alertas ativos", sum(a["estado"] == "Ativo" for a in alerts))
        ]

        for i, (label, value) in enumerate(values):
            card = ttk.Frame(cards, style="Card.TFrame", padding=18)
            card.grid(row=0, column=i, sticky="ew", padx=(0, 12))
            cards.columnconfigure(i, weight=1)

            ttk.Label(card, text=label, style="CardTitle.TLabel").pack(anchor="w")
            ttk.Label(card, text=str(value), style="CardValue.TLabel").pack(anchor="w", pady=(8, 0))

        ttk.Label(
            self,
            text="Eventos recentes",
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(0, 10))

        tree = make_table(
            self,
            ("lote", "tipo", "data", "localizacao", "temperatura"),
            ("Lote", "Tipo", "Data e hora", "Localização", "Temperatura"),
            9
        )

        for e in events[:8]:
            tree.insert(
                "",
                "end",
                values=(
                    e["lote"],
                    e["tipo"],
                    e["dataHora"],
                    e["localizacao"],
                    e["temperatura"]
                )
            )