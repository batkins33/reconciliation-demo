#!/usr/bin/env python3
"""
Reconciliation engine for the Example Facility Services demo.

Joins three independently-sourced exports (invoices, payments, operations
tracker) that are supposed to agree, and checks for discrepancies:
duplicates, missing counterparts, amount/date mismatches, and identifier
typos that survive normalization.

Usage: python3 src/reconcile.py
Reads from ../fixtures/*.csv, writes ../output/reconciliation_summary.csv
and ../output/exceptions.csv.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent))
from normalize import normalize_id, parse_amount, parse_date, edit_distance_le
from classify import classify

ROOT = Path(__file__).parent.parent
FIXTURES = ROOT / "fixtures"
OUTPUT = ROOT / "output"


def load(name):
    with open(FIXTURES / name, newline="") as f:
        return list(csv.DictReader(f))


CENT = Decimal("0.01")


def validate(row, table, amount_key, date_key, exceptions, **ids):
    """Parse a copy once, before missing references can skip validation."""
    def warn(kind, key):
        issue = classify(kind, **{k: v for k, v in ids.items() if v is not None})
        issue["explanation"] = f'{table}.{key} - {issue["explanation"]}'
        exceptions.append(issue)

    raw = row.get(amount_key)
    amount = parse_amount(raw)
    if amount is None:
        warn("unreadable_amount", amount_key)
    elif "$" in str(raw) or "," in str(raw):
        warn("formatted_amount", amount_key)
    date = parse_date(row.get(date_key))
    if date is None:
        warn("unreadable_date", date_key)
    return {**row, amount_key: amount, date_key: date}


def reconcile(invoices, payments, ops):
    exceptions = []

    invoices = [validate(r, "invoices", "amount", "invoice_date", exceptions,
                         invoice_id=r["invoice_id"]) for r in invoices]

    # --- duplicate invoice IDs ---
    by_inv_id = defaultdict(list)
    for row in invoices:
        by_inv_id[normalize_id(row["invoice_id"])].append(row)
    for norm_id, rows in by_inv_id.items():
        if len(rows) > 1:
            exceptions.append(classify("duplicate_invoice", invoice_id=rows[0]["invoice_id"]))

    invoice_index = {normalize_id(r["invoice_id"]): r for r in invoices}
    invoice_by_project = {normalize_id(r["project_id"]): r["invoice_id"] for r in invoices}
    ops = [validate(r, "operations_tracker", "approved_amount", "completion_date", exceptions,
                    work_order=r["work_order"], invoice_id=invoice_by_project.get(normalize_id(r["project_id"])))
           for r in ops]
    ops_by_project = {normalize_id(r["project_id"]): r for r in ops}

    payment_refs_seen = set()
    payments_by_inv = defaultdict(list)

    # --- payments: existence, date ---
    for pay in payments:
        inv_key = normalize_id(pay["invoice_reference"])
        payment_refs_seen.add(inv_key)
        inv = invoice_index.get(inv_key)
        pay = validate(pay, "payments", "amount", "payment_date", exceptions,
                       payment_id=pay["payment_id"], invoice_id=inv["invoice_id"] if inv else pay["invoice_reference"])
        if inv is None:
            exceptions.append(classify("payment_without_invoice",
                                        invoice_id=pay["invoice_reference"], payment_id=pay["payment_id"]))
            continue
        payments_by_inv[inv_key].append(pay)

        inv_date, pay_date = inv["invoice_date"], pay["payment_date"]
        # abs(): a payment recorded well *before* the invoice date is just as
        # much a data error as one recorded well after it -- both mean the
        # payment date can't be trusted at face value.
        if inv_date and pay_date and abs((pay_date - inv_date).days) > 90:
            exceptions.append(classify("date_out_of_window", invoice_id=inv["invoice_id"], payment_id=pay["payment_id"]))

    # --- payments: amount, aggregated per invoice ---
    # An invoice paid through two or more legitimate installments must be
    # judged on the *total* collected, not each row against the full
    # invoice amount -- comparing row-by-row flags every ordinary
    # installment as a false partial_payment.
    for inv_key, pays in payments_by_inv.items():
        inv = invoice_index[inv_key]
        inv_amt = inv["amount"]
        pay_amts = [p["amount"] for p in pays]
        if inv_amt is None or any(amt is None for amt in pay_amts):
            continue
        total_paid = sum(pay_amts)
        # Ground truth seeds these as single-payment scenarios; for a
        # genuinely split payment that still doesn't reconcile, the most
        # recent installment is the one that actually reveals the shortfall
        # or overage, so it's the more useful payment_id to report against.
        representative_payment_id = pays[-1]["payment_id"]
        if total_paid < inv_amt - CENT:
            exceptions.append(classify("partial_payment", invoice_id=inv["invoice_id"], payment_id=representative_payment_id))
        elif total_paid > inv_amt + CENT:
            exceptions.append(classify("overpayment", invoice_id=inv["invoice_id"], payment_id=representative_payment_id))

    # --- invoices: blank ids, missing payment, missing from ops, ops cross-checks ---
    for inv in invoices:
        if not inv["customer_id"].strip() or not inv["invoice_id"].strip():
            exceptions.append(classify("blank_identifier", invoice_id=inv["invoice_id"] or "(blank)"))
            continue  # a blank identifier makes further joins unreliable -- report and move on

        inv_key = normalize_id(inv["invoice_id"])
        if inv_key not in payment_refs_seen:
            exceptions.append(classify("missing_payment", invoice_id=inv["invoice_id"]))

        proj_key = normalize_id(inv["project_id"])
        op = ops_by_project.get(proj_key)
        if op is None:
            exceptions.append(classify("missing_from_operations", invoice_id=inv["invoice_id"]))
            continue

        if op["billing_status"].strip().lower() == "cancelled":
            exceptions.append(classify("cancelled_still_billed", invoice_id=inv["invoice_id"], work_order=op["work_order"]))

        inv_amt, op_amt = inv["amount"], op["approved_amount"]
        if inv_amt is not None and op_amt is not None and abs(inv_amt - op_amt) > CENT:
            exceptions.append(classify("amount_mismatch", invoice_id=inv["invoice_id"], work_order=op["work_order"]))

        if normalize_id(inv["customer_id"]) != normalize_id(op["customer_id"]) and \
                edit_distance_le(normalize_id(inv["customer_id"]), normalize_id(op["customer_id"])):
            exceptions.append(classify("id_typo", invoice_id=inv["invoice_id"], work_order=op["work_order"]))

    return exceptions


def write_outputs(exceptions, invoices, payments, ops):
    OUTPUT.mkdir(exist_ok=True)
    matched = len(invoices) - len({e["invoice_id"] for e in exceptions if "invoice_id" in e})

    with open(OUTPUT / "reconciliation_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "value"])
        w.writerow(["invoices_total", len(invoices)])
        w.writerow(["payments_total", len(payments)])
        w.writerow(["operations_rows_total", len(ops)])
        w.writerow(["exceptions_found", len(exceptions)])
        w.writerow(["invoices_with_no_exception", matched])

    with open(OUTPUT / "exceptions.csv", "w", newline="") as f:
        fields = ["type", "severity", "invoice_id", "payment_id", "work_order", "explanation", "suggested_action"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for e in sorted(exceptions, key=lambda x: (x["severity"] != "High", x["severity"] != "Medium", x["type"])):
            w.writerow(e)

    return exceptions


if __name__ == "__main__":
    invoices, payments, ops = load("invoices.csv"), load("payments.csv"), load("operations_tracker.csv")
    exceptions = reconcile(invoices, payments, ops)
    write_outputs(exceptions, invoices, payments, ops)
    print(f"Reconciled {len(invoices)} invoices / {len(payments)} payments / {len(ops)} operations rows.")
    print(f"Found {len(exceptions)} exceptions -> output/exceptions.csv")
