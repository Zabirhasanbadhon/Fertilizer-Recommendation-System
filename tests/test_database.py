import csv
import tempfile
import unittest
from pathlib import Path

from src.database import HistoryDB


def rec(fert="Urea", crop="Maize", ts="2026-01-01T10:00:00", conf=0.9):
    return {"timestamp": ts, "temperature": 30, "humidity": 60, "moisture": 40,
            "soil_type": "Sandy", "crop_type": crop, "nitrogen": 10, "phosphorus": 5,
            "potassium": 3, "fertilizer": fert, "model_name": "Random Forest", "confidence": conf}


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = HistoryDB(Path(self.tmp.name) / "sub" / "h.db")  # creates folder

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_list_count(self):
        i = self.db.add(rec())
        self.assertEqual(self.db.count(), 1)
        self.assertEqual(self.db.get(i)["fertilizer"], "Urea")

    def test_none_confidence(self):
        i = self.db.add(rec(conf=None))
        self.assertIsNone(self.db.get(i)["confidence"])

    def test_search_and_filters(self):
        self.db.add(rec("Urea", "Maize"))
        self.db.add(rec("DAP", "Wheat"))
        self.assertEqual(len(self.db.list(crop="Wheat")), 1)
        self.assertEqual(len(self.db.list(fertilizer="Urea")), 1)
        self.assertEqual(len(self.db.list(search="dap")), 1)
        self.assertEqual(self.db.distinct("crop_type"), ["Maize", "Wheat"])

    def test_delete_and_clear(self):
        a = self.db.add(rec())
        self.db.add(rec())
        self.db.delete(a)
        self.assertEqual(self.db.count(), 1)
        self.db.clear()
        self.assertEqual(self.db.count(), 0)

    def test_sql_injection_is_inert(self):
        self.db.add(rec())
        self.db.list(search="'; DROP TABLE predictions; --")
        self.assertEqual(self.db.count(), 1)

    def test_export_csv(self):
        self.db.add(rec())
        out = Path(self.tmp.name) / "out.csv"
        self.assertEqual(self.db.export_csv(out), 1)
        with open(out, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(rows[0]["fertilizer"], "Urea")


if __name__ == "__main__":
    unittest.main()
