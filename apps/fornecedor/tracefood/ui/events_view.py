
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from apps.fornecedor.tracefood.ui.common import page_heading, make_table, clear_table


class EventsView(ttk.Frame):

    EVENT_TYPES = [
        "Captura",
        "Produção",
        "Transformação",
        "Transporte",
        "Receção",
        "Armazenamento",
        "Embalamento",
        "Expedição",
        "Recolha",
        "Correcao"
    ]

    def __init__(self, parent, service, user):
        super().__init__(parent)

        self.service = service
        self.user = user
        self.vars = {}

        page_heading(
            self,
            "Registo de eventos",
            "Regista acontecimentos associados aos lotes da empresa."
        )

        form = ttk.LabelFrame(self, text="Novo evento", padding=14)
        form.pack(fill="x", pady=(0, 18))

        lots = self.service.get_lots(self.user)

        specs = [
            ("Lote", "lot", [x["codigo"] for x in lots]),
            ("Tipo de evento", "type", self.EVENT_TYPES),
            ("Data e hora (DD/MM/AAAA HH:MM)", "date", None),
            ("Localização", "location", None),
            ("Temperatura (°C)", "temperature", None),
        ]

        for i, (label, key, options) in enumerate(specs):
            r, c = divmod(i, 2)

            cell = ttk.Frame(form)
            cell.grid(
                row=r,
                column=c,
                sticky="ew",
                padx=(0, 16),
                pady=5
            )

            form.columnconfigure(c, weight=1)

            ttk.Label(cell, text=label).pack(anchor="w")

            var = tk.StringVar()
            self.vars[key] = var

            if options is not None:
                widget = ttk.Combobox(
                    cell,
                    textvariable=var,
                    values=options,
                    state="readonly"
                )

                if options:
                    widget.current(0)

            else:
                widget = ttk.Entry(cell, textvariable=var)

            widget.pack(fill="x", pady=(3, 0))

        # Campos exclusivos para correções.
        self.correction_frame = ttk.LabelFrame(
            form,
            text="Dados da correção",
            padding=10
        )

        ttk.Label(
            self.correction_frame,
            text="Evento original"
        ).pack(anchor="w")

        self.original_event = tk.StringVar()

        self.event_combo = ttk.Combobox(
            self.correction_frame,
            textvariable=self.original_event,
            state="readonly"
        )

        self.event_combo.pack(fill="x", pady=(3, 10))

        ttk.Label(
            self.correction_frame,
            text="Motivo da correção"
        ).pack(anchor="w")

        self.correction_reason = tk.StringVar()

        ttk.Entry(
            self.correction_frame,
            textvariable=self.correction_reason
        ).pack(fill="x", pady=(3, 0))

        self.events_by_label = {}

        self.vars["type"].trace_add(
            "write",
            self.toggle_correction
        )

        self.vars["lot"].trace_add(
            "write",
            self.update_correction_events
        )

        ttk.Button(
            form,
            text="Registar evento",
            command=self.save
        ).grid(
            row=3,
            column=0,
            sticky="w",
            pady=(12, 0)
        )

        ttk.Label(
            self,
            text="Histórico de eventos",
            font=("Segoe UI", 13, "bold")
        ).pack(anchor="w", pady=(0, 10))

        self.tree = make_table(
            self,
            ("lot", "type", "date", "location", "temperature"),
            ("Lote", "Tipo", "Data e hora", "Localização", "Temperatura")
        )

        self.update_correction_events()
        self.refresh()

    def toggle_correction(self, *_):
        if self.vars["type"].get() == "Correcao":
            self.correction_frame.grid(
                row=4,
                column=0,
                sticky="w",
                pady=(12, 0)
            )
        else:
            self.correction_frame.grid_remove()

    def update_correction_events(self, *_):
        selected_lot = self.vars["lot"].get()

        self.events_by_label.clear()

        for event in self.service.get_events(self.user):
            if event["lote"] != selected_lot:
                continue

            date = event["dataHora"]

            date_text = (
                date.strftime("%d/%m/%Y %H:%M")
                if date else "Sem data"
            )

            label = (
                f'#{event["idEvento"]} - '
                f'{event["tipo"]} - {date_text}'
            )

            self.events_by_label[label] = event["idEvento"]

        self.event_combo["values"] = list(
            self.events_by_label.keys()
        )

        self.original_event.set("")

        if self.event_combo["values"]:
            self.event_combo.current(0)

    def save(self):
        d = {
            k: v.get().strip()
            for k, v in self.vars.items()
        }

        if not all(d.values()):
            messagebox.showwarning(
                "Dados em falta",
                "Preenche todos os campos.",
                parent=self
            )
            return

        try:
            datetime.strptime(
                d["date"],
                "%d/%m/%Y %H:%M"
            )

            temperature = float(
                d["temperature"].replace(",", ".")
            )

            correction_id = None
            correction_reason = None

            if d["type"] == "Correcao":
                selected = self.original_event.get()

                if not selected:
                    raise ValueError(
                        "Seleciona o evento que pretendes corrigir."
                    )

                correction_id = self.events_by_label[selected]
                correction_reason = self.correction_reason.get().strip()

                if not correction_reason:
                    raise ValueError(
                        "Indica o motivo da correção."
                    )

            self.service.add_event({
                "lot": d["lot"],
                "type": d["type"],
                "date": d["date"],
                "location": d["location"],
                "temperature": str(temperature),
                "idEventocorrigido": correction_id,
                "motivoCorrecao": correction_reason
            }, self.user)

        except ValueError as exc:
            messagebox.showerror(
                "Dados inválidos",
                str(exc),
                parent=self
            )
            return

        except Exception as exc:
            messagebox.showerror(
                "Erro ao registar evento",
                str(exc),
                parent=self
            )
            return

        self.refresh()
        self.update_correction_events()

        self.correction_reason.set("")

        messagebox.showinfo(
            "Evento registado",
            "O evento foi registado com sucesso na base de dados.",
            parent=self
        )

    def refresh(self):
        clear_table(self.tree)

        events = self.service.get_events(self.user)

        for e in events:
            date = e["dataHora"]

            self.tree.insert(
                "",
                "end",
                values=(
                    e["lote"],
                    e["tipo"],
                    date.strftime("%d/%m/%Y %H:%M") if date else "",
                    e["localizacao"],
                    f'{e["temperatura"]} °C'
                    if e["temperatura"] is not None else ""
                )
            )
