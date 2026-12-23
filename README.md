# Multi-System Reconciliation Demo

A small, fully synthetic demonstration of the reconciliation methodology
behind the "Data Reconciliation & Exception Audit" service offer:
normalize inconsistent identifiers, cross-match records across sources
that don't share a common key, classify what doesn't line up, and prove
it with a measured recall number instead of a claimed one.

**Nothing in this repo is real client data.** See
[`docs/privacy-review.md`](docs/privacy-review.md).

## Run it yourself

```bash
python3 fixtures/generate_fixtures.py   # builds invoices.csv / payments.csv / operations_tracker.csv
python3 src/reconcile.py                # writes output/reconciliation_summary.csv + exceptions.csv
python3 tests/test_recall.py            # grades the run against the seeded ground truth
```

No dependencies beyond the Python 3 standard library.

## Layout

```
fixtures/generate_fixtures.py   synthetic data + ground-truth manifest generator
src/normalize.py                id/date/amount normalization
src/reconcile.py                matching engine (3 independent cross-checks)
src/classify.py                 exception taxonomy: severity/explanation/action
tests/test_recall.py            grades output against fixtures/expected_exceptions.json
docs/architecture.md            how the matching logic works
docs/case-study.md              portfolio-facing writeup with real measured results
docs/privacy-review.md          clean-room attestation -- read before publishing anywhere
PORTFOLIO_MANIFEST.md           one-page summary for linking from a profile/site
```

## Current result

33/33 seeded exceptions correctly identified, 0 false positives, across
11 categories (duplicate invoices, missing/orphaned payments, partial
and over-payments, amount mismatches, date-window violations, blank
identifiers, cancelled-but-billed work, and identifier typos that
survive normalization). Full writeup: [`docs/case-study.md`](docs/case-study.md).

## Status

Public portfolio demo, built August 2026. This repository is the
canonical copy: https://github.com/BATKINS33/reconciliation-demo
