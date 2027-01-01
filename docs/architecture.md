# How it works

Three sources, three different keys, one question: do they agree?

```
invoices.csv            payments.csv           operations_tracker.csv
(invoice_id,             (payment_id,            (work_order,
 customer_id,             invoice_reference,       customer_id,
 project_id,              customer_reference,      project_id,
 invoice_date,            payment_date,            completion_date,
 amount, status)          amount, method)          approved_amount,
      \                        |                    billing_status)
       \                       |                        /
        \                      |                       /
         v                     v                      v
                    normalize.py
      (case/punctuation-insensitive IDs, parsed dates/amounts --
       but NOT auto-fixing typos; a real discrepancy should surface,
       not be silently merged away)
                         |
                         v
                    reconcile.py
      three passes:
       1. within invoices.csv       -> duplicate IDs
       2. payments  x invoices      -> missing/orphaned payments,
                                        amount + date mismatches
       3. invoices  x operations    -> missing ops rows, cancelled-
                                        but-billed, amount mismatches,
                                        identifier typos (fuzzy match,
                                        edit distance <= 2)
                         |
                         v
                    classify.py
      (type -> severity / plain-English explanation / suggested action)
                         |
                         v
      output/reconciliation_summary.csv   output/exceptions.csv
```

## Design choices worth calling out

- **Identifier matching.** Formatting variants such as `c-0187` and
  `C0187` compare equal. Customer IDs on linked invoice and operations
  rows that differ by one or two edits trigger `id_typo`.
- **Field validation.** Amounts use decimal arithmetic and US grouping.
  Currency and grouping markers trigger a warning. Invalid amounts and
  dates are reported even on orphan rows. Only comparisons that depend
  on unreadable fields are skipped.
- **Severity is derived from the exception type, not invented per-row** --
  see `classify.py`'s taxonomy. That keeps the output consistent and
  makes it trivial to extend to a new exception category later.
- **Ground-truth grading.** `tests/test_recall.py` checks every detected
  exception against `fixtures/expected_exceptions.json`, the manifest of
  exactly what was seeded. That's what turns "it works" into a number:
  see `case-study.md`.
