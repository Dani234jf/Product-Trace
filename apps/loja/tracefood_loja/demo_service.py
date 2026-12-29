"""Dados de demonstração isolados, mantidos apenas durante a execução."""

import csv
from datetime import date, datetime, timedelta
from pathlib import Path
from decimal import Decimal

from .service import positive_decimal


class DemoService:
    def __init__(self, csv_dir=None):
        self._contexts = [
            dict(loja_id=1, codigo="DEMO01", cidade="Lisboa", utilizador_id=1,
                 username="gestor_demo_1", notificacao=True),
            dict(loja_id=2, codigo="DEMO02", cidade="Covilhã", utilizador_id=2,
                 username="gestor_demo_2", notificacao=True),
        ]
        self._lots = []
        self._receipts = []
        self._sales = []
        self._alerts = []
        if csv_dir:
            self.load_csv(Path(csv_dir))
        else:
            self.seed()

    def seed(self):
        today = date.today()
        for i, (code, name, unit, state) in enumerate([
            ("DEMO-MIR-001", "Mirtilo (125 g)", "emb", "Disponivel"),
            ("DEMO-CER-002", "Cereja", "kg", "Disponivel"),
            ("DEMO-QSE-003", "Queijo Serra da Estrela", "un", "Recolhido"),
        ], 1):
            self._lots.append(dict(idl=i, codigo=code, nome=name, unidadeVenda=unit,
                                   dataValidade=today + timedelta(days=i * 4), estado=state))
            for store in (1, 2):
                self._receipts.append(dict(idl=i, loja=store, quantidade=Decimal(100 * i)))
                self._sales.append(dict(idl=i, loja=store, quantidade=Decimal(10 * i),
                                        preco_unitario=Decimal("2.49"), data_hora=datetime.now()))
        for i, reason, priority, level in [
            (1, "Validade próxima do fim", "Media", 2),
            (3, "Lote recolhido", "Alta", 4),
        ]:
            self._alerts.append(dict(ida=len(self._alerts) + 1, idl=i, motivo=reason,
                                     prioridade=priority, gravidade=level, estado="Ativo",
                                     data_hora=datetime.now()))

    def load_csv(self, directory):
        def read(name, required):
            with (directory / name).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, delimiter=";")
                if not required <= set(reader.fieldnames or []):
                    raise ValueError(f"Colunas em falta em {name}.")
                return list(reader)

        products = {r["codigo_ean"]: r for r in read("produtos.csv", {"codigo_ean", "nome", "unidade"})}
        stores = read("lojas.csv", {"codigo_loja", "cidade"})
        if not stores:
            raise ValueError("O CSV de lojas está vazio.")
        self._contexts = [
            dict(loja_id=i, codigo=r["codigo_loja"], cidade=r["cidade"], utilizador_id=i,
                 username=f"gestor_demo_{i}", notificacao=True)
            for i, r in enumerate(stores, 1)
        ]
        store_ids = {r["codigo"]: r["loja_id"] for r in self._contexts}
        for i, r in enumerate(read("lotes.csv", {"codigo_lote", "codigo_ean", "data_validade"}), 1):
            product = products[r["codigo_ean"]]
            self._lots.append(dict(idl=i, codigo=r["codigo_lote"], nome=product["nome"],
                                   unidadeVenda=product["unidade"],
                                   dataValidade=date.fromisoformat(r["data_validade"]),
                                   estado="Disponivel"))
        lot_ids = {r["codigo"]: r["idl"] for r in self._lots}
        totals = {}
        for r in read("vendas.csv", {"codigo_lote", "codigo_loja", "data_hora",
                                      "quantidade", "preco_unitario"}):
            lot, store = lot_ids[r["codigo_lote"]], store_ids[r["codigo_loja"]]
            qty = positive_decimal(r["quantidade"], 3, "999999999.999")
            price = positive_decimal(r["preco_unitario"], 2, "99999999.99", True)
            self._sales.append(dict(idl=lot, loja=store, quantidade=qty, preco_unitario=price,
                                    data_hora=datetime.fromisoformat(r["data_hora"])))
            totals[lot, store] = totals.get((lot, store), Decimal(0)) + qty
        # Os CSV não incluem receções. Simula o vendido mais 10 unidades por par.
        for (lot, store), qty in totals.items():
            self._receipts.append(dict(idl=lot, loja=store, quantidade=qty + 10))

    def contexts(self):
        return [dict(r) for r in self._contexts]

    def lots(self):
        return [dict(r) for r in self._lots]

    def stock(self, store_id):
        rows = []
        for lot in self._lots:
            received = sum((r["quantidade"] for r in self._receipts
                            if r["loja"] == store_id and r["idl"] == lot["idl"]), Decimal(0))
            if not received:
                continue
            sold = sum((r["quantidade"] for r in self._sales
                        if r["loja"] == store_id and r["idl"] == lot["idl"]), Decimal(0))
            rows.append(dict(lot, recebido=received, vendido=sold, disponivel=received - sold))
        return sorted(rows, key=lambda r: (r["dataValidade"], r["codigo"]))

    def receive(self, lot_id, store_id, quantity):
        qty = positive_decimal(quantity, 3, "999999999.999")
        if not any(r["idl"] == lot_id for r in self._lots):
            raise ValueError("Lote inexistente.")
        self._receipts.append(dict(idl=lot_id, loja=store_id, quantidade=qty,
                                   data_hora=datetime.now()))

    def receipts(self, store_id):
        """Apresenta as entradas mantidas em memória na demonstração."""
        lots = {r["idl"]: r for r in self._lots}
        return [dict(idr=i, data_hora=r.get("data_hora", "Exemplo"),
                     codigo=lots[r["idl"]]["codigo"], nome=lots[r["idl"]]["nome"],
                     quantidade=r["quantidade"], unidadeVenda=lots[r["idl"]]["unidadeVenda"])
                for i, r in enumerate(self._receipts, 1) if r["loja"] == store_id][::-1]

    def sell(self, lot_id, store_id, user_id, quantity, price):
        qty = positive_decimal(quantity, 3, "999999999.999")
        price = positive_decimal(price, 2, "99999999.99", True)
        lot = next((r for r in self.stock(store_id) if r["idl"] == lot_id), None)
        if not lot or lot["estado"] != "Disponivel" or qty > lot["disponivel"]:
            raise ValueError("Lote recolhido ou quantidade indisponível.")
        self._sales.append(dict(idl=lot_id, loja=store_id, quantidade=qty,
                                preco_unitario=price, data_hora=datetime.now()))

    def sales(self, store_id):
        lots = {r["idl"]: r for r in self._lots}
        rows = []
        for i, sale in enumerate(self._sales, 1):
            if sale["loja"] == store_id:
                lot = lots[sale["idl"]]
                rows.append(dict(sale, idv=i, codigo=lot["codigo"], nome=lot["nome"],
                                 total=sale["quantidade"] * sale["preco_unitario"]))
        return sorted(rows, key=lambda r: (r["data_hora"], r["idv"]), reverse=True)

    def alerts(self, store_id):
        received = {r["idl"] for r in self._receipts if r["loja"] == store_id}
        lots = {r["idl"]: r for r in self._lots}
        return [dict(a, codigo=lots[a["idl"]]["codigo"]) for a in self._alerts if a["idl"] in received]

    def resolve_alert(self, alert_id, store_id, user_id):
        if not any(a["ida"] == alert_id and a["estado"] == "Ativo" for a in self.alerts(store_id)):
            raise ValueError("Alerta indisponível.")
        next(a for a in self._alerts if a["ida"] == alert_id)["estado"] = "Resolvido"

    def set_notifications(self, user_id, enabled):
        next(c for c in self._contexts if c["utilizador_id"] == user_id)["notificacao"] = bool(enabled)

    def statistics(self, store_id):
        sales = self.sales(store_id)
        return dict(lotes=len(self.stock(store_id)), vendas=len(sales),
                    receita=sum((s["total"] for s in sales), Decimal(0)),
                    alertas_graves=sum(a["estado"] == "Ativo" and a["gravidade"] >= 3
                                       for a in self.alerts(store_id)),
                    global_graves=sum(a["estado"] == "Ativo" and a["gravidade"] >= 3
                                      for a in self._alerts))
