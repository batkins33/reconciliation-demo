#!/usr/bin/env python3
"""
Grades the reconciliation engine against fixtures/expected_exceptions.json
-- the ground-truth manifest of every exception deliberately seeded into
the synthetic data. This is what turns the demo into a defensible number
("found X of Y seeded exceptions") instead of an unverifiable claim.

Runs the engine itself rather than grading the checked-in output/exceptions.csv:
grading a stale, already-committed file means a regression in the engine
would never fail this check as long as nobody re-ran it and re-committed.

Grades on the full set of fields each ground-truth exception carries (not
just type + invoice_id): two exceptions of the same type on the same
invoice, or one that gets the invoice right but the payment/work-order
detail wrong, must not be able to hide behind a coarser key.

Also fails on any row the engine reports that isn't in ground truth. A
demo whose headline claim is "found X of Y seeded exceptions, matched
against known ground truth" needs that count to be verified, not assumed
-- otherwise a false positive introduced by a future change is silently
absorbed into "found" instead of being caught.

Usage: python3 tests/test_recall.py
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

from reconcile import load, reconcile, write_outputs  # noqa: E402

# Every field a ground-truth exception might carry, beyond type. Not every
# exception type has all of these (see classify.TAXONOMY / fixtures/
# expected_exceptions.json), so absence and "" are treated the same on
# both sides via .get(field, "").
DETAIL_FIELDS = ("invoice_id", "payment_id", "work_order")


def load_expected():
    data = json.loads((ROOT / "fixtures" / "expected_exceptions.json").read_text())
    return data["exceptions"]


def run_engine():
    invoices, payments, ops = load("invoices.csv"), load("payments.csv"), load("operations_tracker.csv")
    exceptions = reconcile(invoices, payments, ops)
    write_outputs(exceptions, invoices, payments, ops)
    return exceptions


def match_key(row):
    return (row.get("type"),) + tuple(row.get(field, "") or "" for field in DETAIL_FIELDS)


def match_ground_truth(expected, found):
    """One-to-one match by key: each found row can satisfy at most one

    expected row and vice versa, so duplicate keys (two seeded exceptions
    of the same type on the same invoice) can't let one found row silently
    stand in for both. Returns (misses, unmatched_found_indices).
    """
    found_keys = [match_key(f) for f in found]
    claimed = [False] * len(found)
    misses = []
    for exp in expected:
        key = match_key(exp)
        matched = False
        for i, fk in enumerate(found_keys):
            if not claimed[i] and fk == key:
                claimed[i] = True
                matched = True
                break
        if not matched:
            misses.append(exp)
    unmatched_found = [i for i, was_claimed in enumerate(claimed) if not was_claimed]
    return misses, unmatched_found


def main():
    expected = load_expected()
    found = run_engine()

    misses, unmatched_found = match_ground_truth(expected, found)

    by_type_total = defaultdict(int)
    by_type_miss = defaultdict(int)
    for exp in expected:
        by_type_total[exp["type"]] += 1
    for exp in misses:
        by_type_miss[exp["type"]] += 1
    by_type_hit = {t: count - by_type_miss[t] for t, count in by_type_total.items()}

    total = len(expected)
    hit = total - len(misses)

    print(f"Recall: {hit}/{total} seeded exceptions correctly identified ({hit/total:.0%})\n")
    print(f"{'category':<28}{'found':>8}{'seeded':>8}")
    for t in sorted(by_type_total):
        print(f"{t:<28}{by_type_hit[t]:>8}{by_type_total[t]:>8}")

    if misses:
        print("\nMissed:")
        for m in misses:
            print(f"  {m['type']}: {m}")

    false_positives = len(unmatched_found)
    print(f"\nTotal rows in exceptions.csv: {len(found)} "
          f"({hit} matched ground truth, {false_positives} unexplained).")
    if unmatched_found:
        print("\nUnexplained (false positive) rows:")
        for i in unmatched_found:
            print(f"  {found[i]}")

    return 0 if hit == total and false_positives == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
