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
python3 tests/test_recall.py            # grades the published seed 42
python3 tests/test_validation.py        # checks exported warnings and comparisons
python3 tests/test_seed_sweep.py        # prints CSV for seeds 1–100 using temporary files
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

## Synthetic test results

The published seed 42 produced 33 matches for 33 seeded exceptions across
11 categories. The [100-seed sweep](docs/seed-sweep.csv) produced 33/33
on each seed, with zero unexplained rows. The grader compares exception
type and record IDs one-to-one. These results apply only to the generated
cases. See the [case study](docs/case-study.md).

Separate tests check all six amount and date fields. Blank or invalid
values generate an `unreadable_amount` or `unreadable_date` entry in
`output/exceptions.csv`. Under the US formatting convention, `$100.00`
and `1,000` generate a `formatted_amount` warning and are compared as
100 and 1000. Quote fields containing commas in CSV input.

## Status

Public portfolio demo, built August 2026. This repository is the
canonical copy: https://github.com/BATKINS33/reconciliation-demo
