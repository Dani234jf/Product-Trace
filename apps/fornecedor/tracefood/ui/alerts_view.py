from tkinter import ttk
from apps.fornecedor.tracefood.ui.common import page_heading, make_table


class AlertsView(ttk.Frame):
    def __init__(self, parent, service, user):
        super().__init__(parent)
        self.user = user
        page_heading(self, "Alertas", "Alertas associados aos lotes da empresa.")
        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 12))
        ttk.Label(filters, text="Prioridade:").pack(side="left")
        self.priority = ttk.Combobox(filters, values=["Todas", "Alta", "Media", "Baixa"], state="readonly", width=12)
        self.priority.current(0)
        self.priority.pack(side="left", padx=8)
        ttk.Label(filters, text="Nível:").pack(side="left", padx=(15, 0))
        self.level = ttk.Combobox(filters, values=["Todos", "1", "2", "3", "4"], state="readonly", width=10)
        self.level.current(0)
        self.level.pack(side="left", padx=8)
        ttk.Button(filters, text="Aplicar filtros", command=self.refresh).pack(side="left", padx=8)
        self.tree = make_table(self, ("lot", "reason", "priority", "level", "status"),
                               ("Lote", "Motivo", "Prioridade", "Nível", "Estado"), 13)
        self.service = service
        self.refresh()

    def refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for a in self.service.get_alerts(self.user):
            prioridade = a["prioridade"]

            if self.priority.get() not in ("", "Todas") and prioridade != self.priority.get():
                continue

            if self.level.get() not in ("", "Todos") and str(a["gravidade"]) != self.level.get():
                continue

            self.tree.insert("", "end", values=(
                a["codigo"],
                a["motivo"],
                prioridade,
                a["gravidade"],
                a["estado"]
            ))
