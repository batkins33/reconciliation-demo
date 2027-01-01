"""Exercise warnings through the exported CSV, including rows that cannot join."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import reconcile


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.inv = dict(invoice_id="I1", customer_id="C1", project_id="P1",
                        invoice_date="2026-01-01", amount="100")
        self.pay = dict(payment_id="A1", invoice_reference="I1",
                        payment_date="2026-01-02", amount="100")
        self.op = dict(work_order="W1", customer_id="C1", project_id="P1",
                       completion_date="2026-01-01", approved_amount="100", billing_status="billed")

    def export(self, *extra):
        sources = ([self.inv], [self.pay, *extra], [self.op])
        with tempfile.TemporaryDirectory() as tmp, patch.object(reconcile, "OUTPUT", Path(tmp)):
            reconcile.write_outputs(reconcile.reconcile(*sources), *sources)
            with open(Path(tmp) / "exceptions.csv", newline="") as stream:
                return list(csv.DictReader(stream))

    def check_field(self, row, key, value, kind, field):
        with patch.dict(row, {key: value}):
            warnings = self.export()
            self.assertEqual([w["type"] for w in warnings], [kind])
            self.assertIn(field, warnings[0]["explanation"])
            self.assertEqual(warnings[0]["invoice_id"], "I1")

    def test_clean(self):
        self.assertEqual(self.export(), [])

    def test_blank_and_unreadable_amounts(self):
        for row, key, field in [(self.inv, "amount", "invoices.amount"),
                                (self.pay, "amount", "payments.amount"),
                                (self.op, "approved_amount", "operations_tracker.approved_amount")]:
            for value in ("", "   ", None, "bad", "NaN", "inf", "1,00", "1.000,00"):
                with self.subTest(field=field, value=value):
                    self.check_field(row, key, value, "unreadable_amount", field)

    def test_dates(self):
        for row, key, table in [(self.inv, "invoice_date", "invoices"),
                                (self.pay, "payment_date", "payments"),
                                (self.op, "completion_date", "operations_tracker")]:
            for value in ("", None, "bad", "2026-02-30"):
                with self.subTest(key=key, value=value):
                    self.check_field(row, key, value, "unreadable_date", table + "." + key)

    def test_currency(self):
        self.check_field(self.pay, "amount", "$100.00", "formatted_amount", "payments.amount")

    def test_grouping(self):
        self.inv["amount"] = self.op["approved_amount"] = "1000"
        self.check_field(self.pay, "amount", "1,000", "formatted_amount", "payments.amount")

    def test_formatting_preserves_comparisons(self):
        self.inv["amount"] = "$1,000.00"
        self.op["approved_amount"] = "$999.00"
        self.pay["amount"] = "1,001"
        self.assertCountEqual([w["type"] for w in self.export()],
                              ["formatted_amount"] * 3 + ["amount_mismatch", "overpayment"])

    def test_invalid_installment(self):
        self.pay["amount"] = "50"
        rows = self.export(dict(self.pay, payment_id="A2", amount=""))
        self.assertEqual([(r["type"], r["payment_id"]) for r in rows], [("unreadable_amount", "A2")])

    def test_orphan(self):
        orphan = dict(self.pay, invoice_reference="I2", payment_id="A2", payment_date="?", amount="?")
        self.assertCountEqual([r["type"] for r in self.export(orphan)],
                              ["payment_without_invoice", "unreadable_amount", "unreadable_date"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
