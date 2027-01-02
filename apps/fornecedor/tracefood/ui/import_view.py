
import csv
from tkinter import filedialog, messagebox, ttk
from apps.fornecedor.tracefood.ui.common import page_heading, make_table, clear_table


class ImportView(ttk.Frame):
    def __init__(self, parent, service, user):
        super().__init__(parent)
        self.service, self.user = service, user
        self.valid_rows, self.preview_errors = [], []

        page_heading(self, "Importação de eventos", "Seleciona um CSV, pré-visualiza os dados e valida as linhas antes de importar.")

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text="Selecionar ficheiro CSV", command=self.select_file).pack(side="left")
        self.path_label = ttk.Label(bar, text="Nenhum ficheiro selecionado", style="Subtitle.TLabel")
        self.path_label.pack(side="left", padx=12)

        self.tree = make_table(
            self,
            ("line", "lot", "order", "type", "date", "location", "temperature", "result", "reason"),
            ("Linha", "Lote", "Ordem", "Tipo", "Data/hora", "Localização", "Temperatura", "Validação", "Motivo da validação"),
            13
        )
        self.tree.column("reason", width=350, minwidth=250, stretch=True)

        self.tree.tag_configure("error", foreground="#b00020", background="#ffe5e5")
        self.tree.tag_configure("valid", foreground="#16733c")
        self.tree.tag_configure("imported", foreground="#16733c", background="#e4f5e9")

        self.summary = ttk.Label(self, text="Aguardando ficheiro…", style="Subtitle.TLabel")
        self.summary.pack(anchor="w", pady=12)

        actions = ttk.Frame(self)
        actions.pack(fill="x")
        self.import_button = ttk.Button(actions, text="Importar linhas válidas", command=self.import_rows, state="disabled")
        self.import_button.pack(side="left")
        ttk.Label(actions, text="CSV separado por ponto e vírgula (;)", style="Subtitle.TLabel").pack(side="left", padx=15)

    def get_error_lines(self, errors):
        return {int(line): str(reason) for line, reason in errors}

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("Ficheiros CSV", "*.csv"), ("Todos os ficheiros", "*.*")])
        if not path:
            return

        try:
            rows, errors = self.service.import_csv_preview(path, self.user)
            with open(path, "r", encoding="utf-8-sig", newline="") as file:
                csv_rows = list(csv.DictReader(file, delimiter=";"))
        except Exception as exc:
            messagebox.showerror("Erro na leitura do CSV", str(exc))
            return

        self.file_path = path
        self.valid_rows, self.preview_errors = rows, errors
        self.path_label.configure(text=path.split("/")[-1].split("\\")[-1])
        clear_table(self.tree)

        error_map = self.get_error_lines(errors)
        valid_map = {row["line"]: row for row in rows}

        for line, row in enumerate(csv_rows, start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}

            if line in error_map:
                result, reason, tag = "Erro", error_map[line], "error"
            elif line in valid_map:
                result, reason, tag = "Válida", "Todos os campos passaram na validação.", "valid"
            else:
                result, reason, tag = "Não validada", "Não foi possível determinar o resultado.", "error"

            self.tree.insert("", "end", values=(
                line, row.get("codigo_lote", ""), row.get("ordem", ""),
                row.get("tipo_evento", ""), row.get("data_hora", ""),
                row.get("localizacao", ""), row.get("temperatura", ""),
                result, reason
            ), tags=(tag,))

        self.summary.configure(text=f"{len(rows)} linha(s) válida(s) | {len(errors)} linha(s) com erro")
        self.import_button.configure(state="normal" if rows else "disabled")

    def import_rows(self):
        if not self.valid_rows:
            messagebox.showwarning("Sem dados", "Não existem linhas válidas para importar.")
            return

        if not messagebox.askyesno("Confirmar importação", f"Importar {len(self.valid_rows)} evento(s) para a base de dados?\n\nSerão também criados os blocos correspondentes no BookLedger."):
            return

        try:
            imported, import_errors = self.service.import_csv_rows(self.valid_rows, self.user)
        except Exception as exc:
            messagebox.showerror("Erro na importação", str(exc))
            return

        error_map = self.get_error_lines(import_errors)
        imported_lines = {row["line"] for row in self.valid_rows} - set(error_map)

        for item in self.tree.get_children():
            values = list(self.tree.item(item, "values"))
            line = int(values[0])

            if line in error_map:
                values[7], values[8], tag = "Erro", error_map[line], "error"
            elif line in imported_lines:
                values[7], values[8], tag = "Importado", "Evento registado com sucesso no BookLedger.", "imported"
            else:
                tag = "valid"

            self.tree.item(item, values=values, tags=(tag,))

        self.valid_rows = []
        self.import_button.configure(state="disabled")

        total_errors = len(self.preview_errors) + len(import_errors)
        self.summary.configure(text=f"{imported} evento(s) importado(s) | {total_errors} erro(s)")

        messagebox.showinfo(
            "Resultado da importação",
            f"Importação concluída.\n\nEventos importados: {imported}\n"
            f"Erros na validação: {len(self.preview_errors)}\n"
            f"Erros durante a importação: {len(import_errors)}"
        )
