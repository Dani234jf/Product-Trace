"""Dados e operações temporárias para experimentar a interface sem SQL Server.

Substituir gradualmente este serviço por chamadas aos repositories/stored procedures.
"""
from datetime import datetime
import csv


class DemoService:
    def __init__(self):
        self.user = {
            "username": "operador",
            "name": "Daniel (demo)",
            "role": "Operador",
            "company_id": 1,
            "company": "Nordic Seafood AS",
        }
        self.lots = [
            {"code": "BAC-NOR-2026-001", "product": "Bacalhau da Noruega", "ean": "5601234567890",
             "production": "15/11/2026", "expiry": "15/11/2027", "quantity": "2500 kg", "status": "Disponível"},
            {"code": "SAL-NOR-2026-014", "product": "Salmão da Noruega", "ean": "5601234567891",
             "production": "02/12/2026", "expiry": "02/12/2027", "quantity": "840 kg", "status": "Disponível"},
            {"code": "BAC-NOR-2026-002", "product": "Bacalhau da Noruega", "ean": "5601234567890",
             "production": "18/11/2026", "expiry": "18/11/2027", "quantity": "1200 kg", "status": "Disponível"},
        ]
        self.events = [
            {"lot": "BAC-NOR-2026-001", "type": "Captura", "date": "15/11/2026 08:30",
             "location": "Mar de Barents, Noruega", "temperature": "-1.5 °C", "company": "Nordic Seafood AS"},
            {"lot": "BAC-NOR-2026-001", "type": "Transformação", "date": "16/11/2026 14:10",
             "location": "Tromsø, Noruega", "temperature": "-18 °C", "company": "Nordic Seafood AS"},
            {"lot": "SAL-NOR-2026-014", "type": "Transporte", "date": "18/12/2026 09:00",
             "location": "Oslo, Noruega → Porto, Portugal", "temperature": "2.5 °C", "company": "Nordic Seafood AS"},
        ]
        self.alerts = [
            {"lot": "SAL-NOR-2026-014", "reason": "Temperatura fora do intervalo", "priority": "Alta", "level": "4 - Crítico", "status": "Ativo"},
            {"lot": "BAC-NOR-2026-001", "reason": "Validade inferior a 30 dias", "priority": "Média", "level": "2 - Atenção", "status": "Ativo"},
        ]
        self.documents = []

    def login(self, username, password):
        # Credenciais demonstrativas. Nunca usar este mecanismo em produção.
        if username.strip() == "operador" and password == "demo123":
            return dict(self.user)
        return None

    def get_lots(self):
        return list(self.lots)

    def get_events(self):
        return list(self.events)

    def get_alerts(self):
        return list(self.alerts)

    def add_lot(self, data):
        if any(x["code"].lower() == data["code"].lower() for x in self.lots):
            raise ValueError("Já existe um lote com esse código.")
        self.lots.insert(0, data)

    def add_event(self, data):
        self.events.insert(0, data)

    def add_document(self, data):
        self.documents.insert(0, data)

    def import_csv_preview(self, path):
        rows = []
        errors = []
        required = {"codigo_lote", "tipo_evento", "data_hora", "localizacao"}
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            headers = set(reader.fieldnames or [])
            missing = required - headers
            if missing:
                raise ValueError("Faltam colunas obrigatórias: " + ", ".join(sorted(missing)))
            for line, row in enumerate(reader, start=2):
                if not row.get("codigo_lote", "").strip():
                    errors.append((line, "Código do lote vazio"))
                elif not any(x["code"] == row["codigo_lote"].strip() for x in self.lots):
                    errors.append((line, "Lote não encontrado nesta empresa"))
                elif not row.get("tipo_evento", "").strip() or not row.get("data_hora", "").strip():
                    errors.append((line, "Tipo de evento ou data/hora em falta"))
                else:
                    rows.append(row)
        return rows, errors

    def import_csv_rows(self, rows):
        for row in rows:
            self.events.insert(0, {
                "lot": row["codigo_lote"].strip(),
                "type": row["tipo_evento"].strip(),
                "date": row["data_hora"].strip(),
                "location": row["localizacao"].strip(),
                "temperature": (row.get("temperatura") or "—").strip(),
                "company": self.user["company"],
            })
