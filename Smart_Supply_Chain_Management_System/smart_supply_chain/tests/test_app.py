"""Run:  python -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import database
import services
import smart


class SupplyChainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        path = Path(self.tmp.name) / "test.db"
        database.init_db(path)
        self.conn = database.connect(path)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def stock(self, pid):
        return self.conn.execute("SELECT stock FROM products WHERE id=?", (pid,)).fetchone()[0]

    def test_sale_reduces_stock(self):
        before = self.stock(1)
        services.record_sale(self.conn, {"product_id": 1, "quantity": 2})
        self.assertEqual(self.stock(1), before - 2)

    def test_cannot_oversell(self):
        with self.assertRaises(ValueError):
            services.record_sale(self.conn, {"product_id": 1, "quantity": 9999})

    def test_delivery_adds_stock_once(self):
        before = self.stock(3)
        services.place_order(self.conn, {"product_id": 3, "quantity": 10})
        services.advance_order(self.conn, {"order_id": 1})
        services.advance_order(self.conn, {"order_id": 1})
        self.assertEqual(self.stock(3), before + 10)
        with self.assertRaises(ValueError):
            services.advance_order(self.conn, {"order_id": 1})

    def test_ordering_clears_reorder_alert(self):
        item = next(p for p in smart.analyse(self.conn) if p["status"] == "Reorder")
        services.place_order(self.conn, {"product_id": item["id"],
                                         "quantity": item["suggested_order"]})
        after = next(p for p in smart.analyse(self.conn) if p["id"] == item["id"])
        self.assertEqual(after["status"], "OK")


if __name__ == "__main__":
    unittest.main()
