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

Published seed 42 used 88 invoices / 90 payments / 82 operations rows, with 33
exceptions deliberately seeded across 11 categories:

| Result | Value |
|---|---|
| Seeded exceptions | 33, across 11 categories |
| Correctly identified | **33 / 33** |
| Unexplained output rows | 0 |

The [sweep results](seed-sweep.csv) show 33 of 33 on each of 100 seeds
with no extra rows. Each run compares the exported exception type and
record IDs with the generated manifest. The sweep also verifies that
regenerating seed 42 reproduces the three CSVs and manifest byte for byte.

Separate validation tests cover unreadable amounts and dates. For example,
a payment of `$100.00` against a 100 invoice generates a formatting warning.
An unreadable payment amount flags the source field and prevents a
misleading comparison against an incomplete payment total.

## Sample output

A few real rows from `output/exceptions.csv` (unedited):

| Type | Severity | Invoice | Explanation | Suggested action |
|---|---|---|---|---|
| cancelled_still_billed | High | INV-1085 | Work is marked cancelled in operations but an invoice was still issued. | Review for credit/void; possible billing error. |
| duplicate_invoice | High | INV-1058 | Same invoice ID appears more than once in the invoice source. | Deduplicate source file before billing. |
| missing_payment | High | INV-1061 | Invoice is marked sent but no corresponding payment record exists. | Confirm receivable status with the customer. |
| id_typo | Low | INV-1072 | Customer ID differs between sources by more than formatting -- likely a data-entry error. | Normalize/correct the identifier at the source. |

## Limits

The sweep varies the generated records within the same 11 scenarios.
It does not measure throughput, performance on client data, or detection
of errors outside the tested rules.

## Tools

Python (stdlib only — csv, json), plus a from-scratch fixture generator
and a ground-truth grading test. No external services, no client data.
