#!/usr/bin/env python3
"""
Generates a fully synthetic three-source dataset for "Example Facility
Services" (a fictional commercial facility-services company) plus a ground
-truth manifest of every exception deliberately seeded into it.

CLEAN-ROOM NOTE: every id, name, date, and dollar amount below is invented
by this script for demonstration purposes. Nothing here is derived from,
modeled on, or adapted from any real client, employer, or project dataset.
See ../docs/privacy-review.md for the explicit attestation.

Deterministic: fixed random seed so the fixtures and expected results are
reproducible run to run.
"""
import argparse
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

parser = argparse.ArgumentParser(description="Generate synthetic reconciliation inputs.")
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--output-dir", type=Path)
args = parser.parse_args()
if args.seed != 42 and (args.output_dir or Path(__file__).parent).resolve() == Path(__file__).resolve().parent:
    parser.error("Use a separate --output-dir for alternate seeds.")
random.seed(args.seed)
OUT = args.output_dir or Path(__file__).parent
OUT.mkdir(parents=True, exist_ok=True)
CUSTOMERS = [f"C-{i:04d}" for i in range(1, 31)]
PROJECTS = [f"P-{i:04d}" for i in range(1, 51)]
BASE_DATE = date(2026, 1, 5)

invoices = []
payments = []
ops = []
exceptions = []  # ground truth: {id, type, severity, records}

inv_seq = 1000
pay_seq = 5000
wo_seq = 9000
proj_seq = 100


def next_ids():
    """Each trio gets its own unique project_id (in addition to the shared
    PROJECTS pool used for cosmetic variety on clean rows) so that
    invoice<->operations matching in reconcile.py has an unambiguous key
    to join on -- exactly like a real project/work-order number would."""
    global inv_seq, pay_seq, wo_seq, proj_seq
    inv_seq += 1
    pay_seq += 1
    wo_seq += 1
    proj_seq += 1
    return f"INV-{inv_seq}", f"PAY-{pay_seq}", f"WO-{wo_seq}"


def next_project():
    global proj_seq
    proj_seq += 1
    return f"P-{proj_seq:04d}"


def rand_date(start, spread_days=45):
    return start + timedelta(days=random.randint(0, spread_days))


def add_clean_trio():
    inv_id, pay_id, wo_id = next_ids()
    cust = random.choice(CUSTOMERS)
    proj = next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    pay_date = rand_date(inv_date, 20)
    completion = rand_date(inv_date, 10)

    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": pay_date.isoformat(), "amount": amount, "payment_method": random.choice(["ACH", "check", "card"])})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": completion.isoformat(), "approved_amount": amount, "billing_status": "billed"})


def add_clean_split_payment_trio():
    """An invoice paid through two legitimate installments that together

    equal the invoice amount exactly. No exception expected: this is the
    scenario reconcile.py's aggregated-per-invoice amount check exists for
    -- comparing each installment against the full invoice amount
    individually (the pre-fix behavior) would wrongly flag both rows as
    partial_payment even though the invoice is fully paid.
    """
    inv_id, pay_id_1, wo_id = next_ids()
    global pay_seq
    pay_seq += 1
    pay_id_2 = f"PAY-{pay_seq}"
    cust = random.choice(CUSTOMERS)
    proj = next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(1000, 9000), 2)
    first = round(amount * random.uniform(0.3, 0.6), 2)
    second = round(amount - first, 2)
    completion = rand_date(inv_date, 10)

    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id_1, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 10).isoformat(), "amount": first, "payment_method": "ACH"})
    payments.append({"payment_id": pay_id_2, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 20).isoformat(), "amount": second, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": completion.isoformat(), "approved_amount": amount, "billing_status": "billed"})


# 50 clean, fully-reconciled trios
for _ in range(50):
    add_clean_trio()

# 5 clean trios paid via two legitimate installments -- proves the
# aggregated amount check doesn't false-positive on ordinary split payments.
for _ in range(5):
    add_clean_split_payment_trio()


def seed(exc_type, builder):
    """builder() returns (severity, involved: dict) and mutates the three lists."""
    for _ in range(3):
        severity, involved = builder()
        exceptions.append({"type": exc_type, "severity": severity, **involved})


def b_duplicate_invoice():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    row = {"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
           "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"}
    invoices.append(dict(row))
    invoices.append(dict(row))  # exact duplicate row
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": amount, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "High", {"invoice_id": inv_id}


def b_missing_payment():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    # no payment row at all
    return "High", {"invoice_id": inv_id}


def b_payment_without_invoice():
    inv_id, pay_id, wo_id = next_ids()
    cust = random.choice(CUSTOMERS)
    amount = round(random.uniform(400, 9000), 2)
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(BASE_DATE, 20).isoformat(), "amount": amount, "payment_method": "check"})
    # no invoice row exists for inv_id
    return "High", {"invoice_id": inv_id, "payment_id": pay_id}


def b_partial_payment():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(1000, 9000), 2)
    paid = round(amount * random.uniform(0.4, 0.85), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": paid, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "Medium", {"invoice_id": inv_id, "payment_id": pay_id}


def b_overpayment():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 5000), 2)
    paid = round(amount * random.uniform(1.1, 1.3), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": paid, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "Medium", {"invoice_id": inv_id, "payment_id": pay_id}


def b_id_typo():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    # Swapping 11 or 22 would leave the customer ID unchanged. Substitute
    # one digit in that case without consuming another random draw.
    if cust[-1] == cust[-2]:
        bad_cust = cust[:-1] + str((int(cust[-1]) + 1) % 10)
    else:
        bad_cust = cust[:-2] + cust[-1] + cust[-2]
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": amount, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": bad_cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "Low", {"invoice_id": inv_id, "work_order": wo_id}


_date_out_of_window_calls = 0


def b_date_out_of_window():
    # Alternates late/early across the 3 seeded instances so ground truth
    # covers both directions -- a payment recorded well *before* the
    # invoice date is just as much a data error as one well after it, and
    # only seeding late cases would let a one-sided window check pass
    # every test while still missing early-date errors in real data.
    global _date_out_of_window_calls
    is_early = _date_out_of_window_calls % 2 == 1
    _date_out_of_window_calls += 1

    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    offset = timedelta(days=random.randint(120, 200))  # far outside 90-day window
    pay_date = inv_date - offset if is_early else inv_date + offset
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": pay_date.isoformat(), "amount": amount, "payment_method": "check"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "Low", {"invoice_id": inv_id, "payment_id": pay_id}


def b_amount_mismatch():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    inv_amount = round(random.uniform(1000, 9000), 2)
    ops_amount = round(inv_amount + random.choice([-1, 1]) * random.uniform(50, 400), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": inv_amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": inv_amount, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": ops_amount, "billing_status": "billed"})
    return "Medium", {"invoice_id": inv_id, "work_order": wo_id}


def b_blank_identifier():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": "", "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": amount, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "billed"})
    return "High", {"invoice_id": inv_id}


def b_cancelled_still_billed():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": amount, "payment_method": "ACH"})
    ops.append({"work_order": wo_id, "customer_id": cust, "project_id": proj,
                "completion_date": rand_date(inv_date, 5).isoformat(), "approved_amount": amount, "billing_status": "cancelled"})
    return "High", {"invoice_id": inv_id, "work_order": wo_id}


def b_missing_from_operations():
    inv_id, pay_id, wo_id = next_ids()
    cust, proj = random.choice(CUSTOMERS), next_project()
    inv_date = rand_date(BASE_DATE)
    amount = round(random.uniform(400, 9000), 2)
    invoices.append({"invoice_id": inv_id, "customer_id": cust, "project_id": proj,
                      "invoice_date": inv_date.isoformat(), "amount": amount, "status": "sent"})
    payments.append({"payment_id": pay_id, "invoice_reference": inv_id, "customer_reference": cust,
                      "payment_date": rand_date(inv_date, 15).isoformat(), "amount": amount, "payment_method": "ACH"})
    # no operations_tracker row at all for this project
    return "Medium", {"invoice_id": inv_id}


for exc_type, builder in [
    ("duplicate_invoice", b_duplicate_invoice),
    ("missing_payment", b_missing_payment),
    ("payment_without_invoice", b_payment_without_invoice),
    ("partial_payment", b_partial_payment),
    ("overpayment", b_overpayment),
    ("id_typo", b_id_typo),
    ("date_out_of_window", b_date_out_of_window),
    ("amount_mismatch", b_amount_mismatch),
    ("blank_identifier", b_blank_identifier),
    ("cancelled_still_billed", b_cancelled_still_billed),
    ("missing_from_operations", b_missing_from_operations),
]:
    seed(exc_type, builder)

random.shuffle(invoices)
random.shuffle(payments)
random.shuffle(ops)

with open(OUT / "invoices.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["invoice_id", "customer_id", "project_id", "invoice_date", "amount", "status"])
    w.writeheader(); w.writerows(invoices)

with open(OUT / "payments.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["payment_id", "invoice_reference", "customer_reference", "payment_date", "amount", "payment_method"])
    w.writeheader(); w.writerows(payments)

with open(OUT / "operations_tracker.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["work_order", "customer_id", "project_id", "completion_date", "approved_amount", "billing_status"])
    w.writeheader(); w.writerows(ops)

with open(OUT / "expected_exceptions.json", "w") as f:
    json.dump({"exceptions": exceptions, "count": len(exceptions)}, f, indent=2)

print(f"Generated {len(invoices)} invoices, {len(payments)} payments, {len(ops)} ops rows.")
print(f"Seeded {len(exceptions)} ground-truth exceptions across {len(set(e['type'] for e in exceptions))} categories.")
