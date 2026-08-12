# Multi-System Reconciliation Demo

**This is a portfolio demonstration built on fully synthetic data — not a
client result.** See [`privacy-review.md`](privacy-review.md) for the
clean-room attestation.

## The scenario

A fictional company, **Example Facility Services**, runs three
disconnected systems that are all supposed to describe the same work:

- an **invoicing** export (what was billed)
- a **payments** export (what was collected)
- an **operations tracker** (what was actually done and approved)

In most small and mid-size operations, these three exports live in
different tools, get compared by hand in a spreadsheet, and drift apart
without anyone noticing until a pay application, an audit, or a customer
complaint forces the question.

## What the engine found

Run against 88 invoices / 90 payments / 82 operations rows, with 33
exceptions deliberately seeded across 11 categories:

| Result | Value |
|---|---|
| Seeded exceptions | 33, across 11 categories |
| Correctly identified | **33 / 33 (100%)** |
| False positives | 0 |
| Clean, fully-reconciled invoices | 55 / 88 |

That recall number is measured, not asserted — `tests/test_recall.py`
grades every run against the ground-truth manifest that was generated
alongside the data. Re-running `fixtures/generate_fixtures.py` with a
different seed and re-testing is the honest way to check this claim
yourself.

## Sample output

A few real rows from `output/exceptions.csv` (unedited):

| Type | Severity | Invoice | Explanation | Suggested action |
|---|---|---|---|---|
| cancelled_still_billed | High | INV-1085 | Work is marked cancelled in operations but an invoice was still issued. | Review for credit/void; possible billing error. |
| duplicate_invoice | High | INV-1058 | Same invoice ID appears more than once in the invoice source. | Deduplicate source file before billing. |
| missing_payment | High | INV-1061 | Invoice is marked sent but no corresponding payment record exists. | Confirm receivable status with the customer. |
| id_typo | Low | INV-1072 | Customer ID differs between sources by more than formatting -- likely a data-entry error. | Normalize/correct the identifier at the source. |

## What this proves, and what it doesn't

**Proves:** the underlying reconciliation methodology — normalize,
cross-match across independent sources, classify by severity, explain in
plain language, suggest a next action — works, is testable, and scales
past a size a person would reasonably do by hand.

**Doesn't prove:** performance on a specific client's real data, which
will have messier schemas, larger volumes, and edge cases this synthetic
set doesn't cover. Every real engagement starts with a short scoping
step for exactly that reason.

## Tools

Python (stdlib only — csv, json), plus a from-scratch fixture generator
and a ground-truth grading test. No external services, no client data.
