import unittest
from decimal import Decimal
from unittest.mock import MagicMock

from tracefood_loja.service import LojaService, positive_decimal


class DecimalTests(unittest.TestCase):
    def test_accepts_comma_and_precision(self):
        self.assertEqual(positive_decimal("1,250", 3, "999"), Decimal("1.250"))

    def test_rejects_invalid_values(self):
        for value in ("", "NaN", "Infinity", "-1", "0", "0.0001", "1000"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                positive_decimal(value, 3, "999")

    def test_zero_price(self):
        self.assertEqual(positive_decimal("0", 2, "99", True), Decimal(0))


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value
        self.service = LojaService(lambda: self.connection)

    def test_sale_calls_procedure(self):
        self.service.sell(2, 3, 4, "1.5", "2.49")
        sql, params = self.cursor.execute.call_args.args
        self.assertIn("usp_RegistarVenda", sql)
        self.assertEqual(params, (2, 3, Decimal("1.5"), Decimal("2.49"), 4))
        self.connection.commit.assert_called_once()
        self.connection.close.assert_called_once()

    def test_failure_rolls_back(self):
        self.cursor.execute.side_effect = RuntimeError("falha")
        with self.assertRaises(RuntimeError):
            self.service.receive(2, 3, "1")
        self.connection.rollback.assert_called_once()
        self.connection.close.assert_called_once()

    def test_invalid_sale_does_not_open_connection(self):
        factory = MagicMock()
        with self.assertRaises(ValueError):
            LojaService(factory).sell(1, 2, 3, "0", "1")
        factory.assert_not_called()

    def test_resolve_missing_alert(self):
        self.cursor.rowcount = 0
        with self.assertRaises(ValueError):
            self.service.resolve_alert(1, 2, 3)
        self.connection.rollback.assert_called_once()


if __name__ == "__main__":
    unittest.main()
