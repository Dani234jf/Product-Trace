
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import hashlib
import shutil
from pathlib import Path

from apps.fornecedor.tracefood.ui.common import page_heading, make_table


class DocumentsView(ttk.Frame):

    DOCUMENT_TYPES = [
        "Guia de transporte",
        "Declaração aduaneira",
        "Certificado sanitário",
        "Análise laboratorial",
        "Fatura",
        "Outro"
    ]

    def __init__(self, parent, service, user):
        super().__init__(parent)

        self.service = service
        self.user = user

        # Pasta onde ficam guardadas as cópias dos documentos.
        self.documents_dir = Path.cwd() / "documents"

        self.file = None
        self.events_by_label = {}

        page_heading(
            self,
            "Documentos",
            "Associa documentos a eventos e verifica a sua integridade através de SHA-256."
        )

        form = ttk.LabelFrame(
            self,
            text="Associar documento",
            padding=14
        )
        form.pack(fill="x", pady=(0, 18))

        self.event = tk.StringVar()
        self.kind = tk.StringVar(value=self.DOCUMENT_TYPES[0])
        self.reference = tk.StringVar()
        self.file_path = tk.StringVar()

        # Evento
        ttk.Label(form, text="Evento").grid(
            row=0, column=0, sticky="w"
        )

        self.event_combo = ttk.Combobox(
            form,
            textvariable=self.event,
            state="readonly",
            width=45
        )
        self.event_combo.grid(
            row=1, column=0, padx=(0, 12), pady=5, sticky="ew"
        )

        # Tipo de documento
        ttk.Label(form, text="Tipo de documento").grid(
            row=0, column=1, sticky="w"
        )

        ttk.Combobox(
            form,
            textvariable=self.kind,
            values=self.DOCUMENT_TYPES,
            state="readonly",
            width=25
        ).grid(
            row=1, column=1, padx=(0, 12), pady=5
        )

        # Referência
        ttk.Label(form, text="Referência").grid(
            row=0, column=2, sticky="w"
        )

        ttk.Entry(
            form,
            textvariable=self.reference,
            width=22
        ).grid(
            row=1, column=2, padx=(0, 12), pady=5
        )

        # Seleção do ficheiro
        ttk.Button(
            form,
            text="Escolher ficheiro",
            command=self.choose_file
        ).grid(
            row=1, column=3, padx=4
        )

        # Guardar
        ttk.Button(
            form,
            text="Associar documento",
            command=self.save
        ).grid(
            row=2, column=0, sticky="w", pady=(12, 0)
        )

        self.file_label = ttk.Label(
            form,
            textvariable=self.file_path,
            style="Subtitle.TLabel"
        )
        self.file_label.grid(
            row=2, column=1, columnspan=3,
            sticky="w", pady=(12, 0)
        )

        form.columnconfigure(0, weight=1)

        # Tabela de documentos associados
        self.tree = make_table(
            self,
            ("event", "kind", "reference", "filename", "hash"),
            ("Evento", "Tipo", "Referência", "Ficheiro", "SHA-256"),
            10
        )

        self.refresh_events()
        self.refresh_documents()

    def refresh_events(self):
        """Carrega os eventos da empresa autenticada."""

        try:
            events = self.service.get_events(self.user)

            self.events_by_label.clear()
            labels = []

            for event in events:
                event_id = event["idEvento"]

                label = (
                    f'#{event_id} - {event["tipo"]} - '
                    f'{event["lote"]} - {event["dataHora"]}'
                )

                self.events_by_label[label] = event_id
                labels.append(label)

            self.event_combo["values"] = labels

            if labels:
                self.event.set(labels[0])
            else:
                self.event.set("")

        except Exception as error:
            messagebox.showerror(
                "Erro",
                f"Não foi possível carregar os eventos:\n{error}"
            )

    def refresh_documents(self):
        """Atualiza a tabela com os documentos guardados na BD."""

        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            documents = self.service.get_documents(self.user)

            for document in documents:
                digest = document["hashFicheiro"].strip()

                # Recuperar o nome original através do ficheiro local.
                matches = list(
                    self.documents_dir.glob(f"{digest}__*")
                )

                filename = (
                    matches[0].name.split("__", 1)[1]
                    if matches
                    else "Ficheiro em falta"
                )

                event_label = (
                    f'#{document["idEvento"]} - '
                    f'{document["eventoTipo"]} - '
                    f'{document["lote"]} - '
                    f'{document["dataHora"]}'
                )

                self.tree.insert(
                    "",
                    "end",
                    values=(
                        event_label,
                        document["tipo"],
                        document["referencia"],
                        filename,
                        digest
                    )
                )

        except Exception as error:
            messagebox.showerror(
                "Erro",
                f"Não foi possível carregar os documentos:\n{error}"
            )

    def choose_file(self):
        """Abre a janela de seleção de ficheiros."""

        path = filedialog.askopenfilename(
            title="Selecionar documento",
            filetypes=[
                ("Todos os ficheiros", "*.*"),
                ("Documentos PDF", "*.pdf"),
                ("Imagens", "*.png *.jpg *.jpeg")
            ]
        )

        if path:
            self.file = Path(path)
            self.file_path.set(self.file.name)

    @staticmethod
    def calculate_hash(path):
        """Calcula o SHA-256 do ficheiro por blocos."""

        digest = hashlib.sha256()

        with open(path, "rb") as file:
            for chunk in iter(lambda: file.read(65536), b""):
                digest.update(chunk)

        return digest.hexdigest().upper()

    def save(self):
        """Guarda o ficheiro e associa-o ao evento na BD."""

        event_label = self.event.get()
        reference = self.reference.get().strip()

        if not event_label or event_label not in self.events_by_label:
            messagebox.showwarning(
                "Dados em falta",
                "Seleciona um evento."
            )
            return

        if not reference:
            messagebox.showwarning(
                "Dados em falta",
                "Indica a referência do documento."
            )
            return

        if not self.file or not self.file.is_file():
            messagebox.showwarning(
                "Dados em falta",
                "Seleciona um ficheiro válido."
            )
            return

        copied_new_file = False
        destination = None

        try:
            # Calcular o hash.
            digest = self.calculate_hash(self.file)

            # Criar a pasta, caso ainda não exista.
            self.documents_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            # O hash permite identificar o ficheiro sem guardar
            # o seu caminho na base de dados.
            destination = (
                self.documents_dir /
                f"{digest}__{self.file.name}"
            )

            # Evitar duplicar ficheiros.
            if not destination.exists():
                shutil.copy2(self.file, destination)
                copied_new_file = True

            data = {
                "event_id": self.events_by_label[event_label],
                "kind": self.kind.get(),
                "reference": reference,
                "hash": digest
            }

            # Inserir documento e associação na BD.
            self.service.add_document(data, self.user)

            # A BD confirmou a operação. Não eliminar a cópia.
            copied_new_file = False

            self.reference.set("")
            self.file = None
            self.file_path.set("")

            self.refresh_documents()

            messagebox.showinfo(
                "Sucesso",
                "Documento associado com sucesso!\n\n"
                f"SHA-256: {digest}"
            )

        except Exception as error:

            # Se a BD falhou, eliminar apenas a cópia criada
            # nesta operação. Nunca apagar um ficheiro anterior.
            if copied_new_file and destination and destination.exists():
                try:
                    destination.unlink()
                except OSError:
                    pass

            messagebox.showerror(
                "Erro ao associar documento",
                f"Não foi possível guardar o documento:\n\n{error}"
            )
