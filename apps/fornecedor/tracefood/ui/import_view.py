import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tracefood.ui.common import page_heading, make_table, clear_table


class ImportView(ttk.Frame):
    def __init__(self, parent, service, user):
        super().__init__(parent)
        self.service = service
        self.valid_rows = []
        page_heading(self, "Importação de eventos", "Seleciona um CSV, pré-visualiza os dados e valida as linhas antes de importar.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Button(bar, text="Selecionar ficheiro CSV", command=self.select_file).pack(side="left")
        self.path_label = ttk.Label(bar, text="Nenhum ficheiro selecionado", style="Subtitle.TLabel")
        self.path_label.pack(side="left", padx=12)
        self.tree = make_table(self, ("line", "lot", "type", "date", "location", "temperature", "result"),
                               ("Linha", "Lote", "Tipo", "Data/hora", "Localização", "Temperatura", "Validação"), 13)
        self.summary = ttk.Label(self, text="Aguardando ficheiro…", style="Subtitle.TLabel")
        self.summary.pack(anchor="w", pady=12)
        actions = ttk.Frame(self)
        actions.pack(fill="x")
        ttk.Button(actions, text="Importar linhas válidas (demo)", command=self.import_rows).pack(side="left")
        ttk.Label(actions, text="Colunas obrigatórias: codigo_lote, tipo_evento, data_hora, localizacao",
                  style="Subtitle.TLabel").pack(side="left", padx=15)

    def select_file(self):
        path = filedialog.askopenfilename(filetypes=[("Ficheiros CSV", "*.csv"), ("Todos os ficheiros", "*.*")])
        if not path:
            return
        try:
            rows, errors = self.service.import_csv_preview(path)
        except Exception as exc:
            messagebox.showerror("Erro na leitura do CSV", str(exc))
            return
        self.path_label.configure(text=path.split("/")[-1].split("\\")[-1])
        clear_table(self.tree)
        error_map = {line: reason for line, reason in errors}
        self.valid_rows = rows
        row_index = 0
        # A validação devolve os registos válidos e os erros; mostramos ambos.
        with open(path, "r", encoding="utf-8-sig") as f:
            import csv
            reader = csv.DictReader(f)
            for line, row in enumerate(reader, start=2):
                reason = error_map.get(line, "Válida")
                self.tree.insert("", "end", values=(line, row.get("codigo_lote", ""),
                    row.get("tipo_evento", ""), row.get("data_hora", ""), row.get("localizacao", ""),
                    row.get("temperatura", ""), reason))
                row_index += 1
        self.summary.configure(text=f"{len(rows)} linha(s) válida(s) | {len(errors)} linha(s) com erro")
        self._errors = errors

    def import_rows(self):
        if not self.valid_rows:
            messagebox.showwarning("Sem dados", "Não existem linhas válidas para importar.")
            return
        if not messagebox.askyesno("Confirmar importação", f"Importar {len(self.valid_rows)} linha(s) válidas?"):
            return
        self.service.import_csv_rows(self.valid_rows)
        messagebox.showinfo("Importação demo", f"{len(self.valid_rows)} evento(s) adicionados aos dados temporários.")
