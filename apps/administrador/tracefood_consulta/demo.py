import csv
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path


class DemoRepository:
    def store_sales(self):
        """A demonstração de rastreabilidade não contém vendas por loja."""
        return []
    def __init__(self, csv_dir=None):
        self.lots = []
        self.events = []
        self.certs = []
        self.docs = []
        if csv_dir:
            self.load(Path(csv_dir))
        else:
            self.seed()

    def seed(self):
        today = date.today()
        for i, (code, name, category) in enumerate([
            ("DEMO-MIR-001", "Mirtilo (125 g)", "Fruta"),
            ("DEMO-QSE-002", "Queijo Serra da Estrela", "Lacticínios"),
            ("DEMO-CER-003", "Cereja", "Fruta"),
        ], 1):
            company = f"Produtor de exemplo {i}"
            self.lots.append(dict(idl=i, codigo=code, EAN=5600000000000 + i, nome=name,
                                  categoria=category, descricao=name, unidadeVenda="un",
                                  conservacao="Refrigerado", tempMin=0, tempMax=4,
                                  dataProducao=today - timedelta(days=5),
                                  dataValidade=today + timedelta(days=i * 3),
                                  paisOrigem="PT", estado="Disponivel", empresa=company))
            for order, kind, place, temp in [(1, "Producao", "Quinta", None),
                                             (2, "Transporte", "Centro logístico", 3),
                                             (3, "Rececao", "Loja de exemplo", 3)]:
                self.events.append(dict(idl=i, ide=i * 10 + order, ordem=order, tipo=kind,
                                        dataHora=datetime.now() - timedelta(days=4-order),
                                        localizacao=place, temperatura=temp, empresa=company,
                                        papel="Produtor", observacoes="", idEventocorrigido=None,
                                        motivoCorrecao=None))
            self.certs.append(dict(idl=i, empresa=company, nome="Certificação de exemplo",
                                   organismoEmissor="Organismo de exemplo", numero=f"DEMO-{i}",
                                   dataValidade=today + timedelta(days=180)))

    def load(self, directory):
        def read(name):
            with (directory / name).open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream, delimiter=";"))

        products = {r["codigo_ean"]: r for r in read("produtos.csv")}
        companies = {r["gln"]: r for r in read("fornecedores.csv")}
        raw_events = read("eventos.csv")
        for i, r in enumerate(read("lotes.csv"), 1):
            p = products[r["codigo_ean"]]
            company = companies.get(r["gln_produtor"], {})
            self.lots.append(dict(idl=i, codigo=r["codigo_lote"], EAN=r["codigo_ean"],
                                  nome=p["nome"], categoria=p["categoria"], descricao=p["descricao"],
                                  unidadeVenda=p["unidade"], conservacao=p["conservacao"],
                                  tempMin=float(p["temp_min"]), tempMax=float(p["temp_max"]),
                                  dataProducao=date.fromisoformat(r["data_producao"]),
                                  dataValidade=date.fromisoformat(r["data_validade"]),
                                  paisOrigem=r["pais_origem"], estado="Disponivel",
                                  empresa=company.get("nome", r["gln_produtor"])))
        ids = {r["codigo"]: r["idl"] for r in self.lots}
        for i, r in enumerate(raw_events, 1):
            lot_id = ids[r["codigo_lote"]]
            company = companies.get(r["gln_entidade"], {})
            self.events.append(dict(idl=lot_id, ide=i, ordem=int(r["ordem"]), tipo=r["tipo_evento"],
                                    dataHora=datetime.fromisoformat(r["data_hora"]),
                                    localizacao=r["localizacao"],
                                    temperatura=float(r["temperatura"]) if r["temperatura"] else None,
                                    empresa=company.get("nome", r["gln_entidade"]),
                                    papel=company.get("tipo", ""), observacoes=r["observacoes"],
                                    idEventocorrigido=None, motivoCorrecao=None))
            if r["documento_ref"]:
                self.docs.append(dict(idl=lot_id, ordem=int(r["ordem"]), tipo=r["documento_tipo"],
                                      referencia=r["documento_ref"], dataEmissao=None,
                                      entidadeEmissora=None))
        for r in read("certificacoes.csv"):
            company = companies.get(r["gln"], {})
            self.certs.append(dict(empresa=company.get("nome", r["gln"]), nome=r["certificacao"],
                                   organismoEmissor=r["organismo"], numero=r["numero"],
                                   dataValidade=r["validade"]))

    def search(self, term):
        term = term.strip().casefold()
        return [r.copy() for r in self.lots if term and
                (term in r["codigo"].casefold() or term == str(r["EAN"]))][:100]

    def lot(self, lot_id):
        return next((r.copy() for r in self.lots if r["idl"] == lot_id), None)

    def timeline(self, lot_id):
        return sorted((r.copy() for r in self.events if r["idl"] == lot_id),
                      key=lambda r: (r["dataHora"], r["ordem"]))

    def documents(self, lot_id):
        return [r.copy() for r in self.docs if r["idl"] == lot_id]

    def certificates(self, lot_id):
        names = {r["empresa"] for r in self.timeline(lot_id)}
        lot = self.lot(lot_id)
        if lot:
            names.add(lot["empresa"])
        return [r.copy() for r in self.certs if r["empresa"] in names]

    def statistics(self):
        today = date.today()
        latest = {}
        for event in self.events:
            previous = latest.get(event["idl"])
            if previous is None or (event["dataHora"], event["ordem"]) > (
                    previous["dataHora"], previous["ordem"]):
                latest[event["idl"]] = event
        transport = sum(e["tipo"] == "Transporte" and
                        e["dataHora"] < datetime.now() - timedelta(hours=48)
                        for e in latest.values())
        summary = dict(lotes=len(self.lots), graves=0, transporte=transport,
                       validade=sum(today <= r["dataValidade"] < today + timedelta(days=7)
                                    for r in self.lots))
        counts = Counter((r["empresa"], r["paisOrigem"]) for r in self.lots
                         if today - timedelta(days=30) <= r["dataProducao"] <= today)
        suppliers = [dict(empresa=k[0], pais=k[1], lotes=v) for k, v in counts.items()]
        lots = {r["idl"]: r for r in self.lots}
        readings = Counter((e["dataHora"].year, e["dataHora"].month) for e in self.events
                           if e["temperatura"] is not None and
                           not lots[e["idl"]]["tempMin"] <= e["temperatura"] <= lots[e["idl"]]["tempMax"])
        temperatures = [dict(ano=y, mes=m, total=n) for (y, m), n in sorted(readings.items())]
        return summary, suppliers, temperatures
