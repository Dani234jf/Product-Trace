import unittest
from unittest.mock import MagicMock

from tracefood_consulta.demo import DemoRepository
from tracefood_consulta.repository import SqlRepository


class ConsultaTests(unittest.TestCase):
    def test_search_code_and_ean(self):
        repo = DemoRepository()
        lot = repo.search("DEMO-MIR")[0]
        self.assertEqual(repo.search(str(lot["EAN"]))[0]["idl"], lot["idl"])
        self.assertEqual(repo.search(""), [])

    def test_timeline_and_certificates(self):
        repo = DemoRepository()
        self.assertEqual([r["ordem"] for r in repo.timeline(1)], [1, 2, 3])
        self.assertTrue(repo.certificates(1))
        self.assertIsNotNone(repo.lot(1))
        self.assertIsNone(repo.lot(999))

    def test_statistics(self):
        summary, suppliers, temperatures = DemoRepository().statistics()
        self.assertEqual(summary["lotes"], 3)
        self.assertIsInstance(suppliers, list)
        self.assertIsInstance(temperatures, list)

    def test_sql_search_uses_parameters_and_closes(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value
        cursor.description = [("idl",), ("codigo",)]
        cursor.fetchall.return_value = [(1, "ABC")]
        repo = SqlRepository(lambda: connection)
        self.assertEqual(repo.search(" ABC "), [{"idl": 1, "codigo": "ABC"}])
        self.assertEqual(cursor.execute.call_args.args[1], ("ABC", "ABC"))
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
