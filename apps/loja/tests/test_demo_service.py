import unittest
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from tracefood_loja.demo_service import DemoService


class DemoTests(unittest.TestCase):
    def test_sale_changes_stock_only_in_current_instance(self):
        demo = DemoService()
        before = demo.stock(1)[0]["disponivel"]
        demo.sell(1, 1, 1, "1.5", "2.49")
        self.assertEqual(demo.stock(1)[0]["disponivel"], before - Decimal("1.5"))
        self.assertEqual(DemoService().stock(1)[0]["disponivel"], before)

    def test_recalled_and_excess_sales_rejected(self):
        demo = DemoService()
        for lot, qty in ((3, "1"), (1, "99999")):
            with self.assertRaises(ValueError):
                demo.sell(lot, 1, 1, qty, "2")

    def test_alert_resolution_and_receipt(self):
        demo = DemoService()
        demo.receive(1, 1, "2")
        demo.resolve_alert(1, 1, 1)
        self.assertEqual(demo.alerts(1)[0]["estado"], "Resolvido")
        self.assertEqual(DemoService().alerts(1)[0]["estado"], "Ativo")

    def test_csv_loading(self):
        with TemporaryDirectory() as directory:
            files = {
                "produtos.csv": "codigo_ean;nome;unidade\n123;Produto;kg\n",
                "lojas.csv": "codigo_loja;cidade\nL01;Lisboa\n",
                "lotes.csv": "codigo_lote;codigo_ean;data_validade\nA;123;2027-01-01\n",
                "vendas.csv": "codigo_lote;codigo_loja;data_hora;quantidade;preco_unitario\nA;L01;2026-12-01T12:00:00;2;3.50\n",
            }
            for name, content in files.items():
                (Path(directory) / name).write_text(content, encoding="utf-8")
            demo = DemoService(directory)
            self.assertEqual(demo.stock(1)[0]["disponivel"], Decimal(10))
            self.assertEqual(demo.statistics(1)["receita"], Decimal("7.00"))


if __name__ == "__main__":
    unittest.main()
