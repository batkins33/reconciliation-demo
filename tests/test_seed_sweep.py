"""Run the full reconciliation and one-to-one grader in isolated directories."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import test_recall
import reconcile

FIXTURES = test_recall.ROOT / "fixtures"


def check_seed(seed):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        subprocess.run([sys.executable, str(FIXTURES / "generate_fixtures.py"),
                        "--seed", str(seed), "--output-dir", tmp],
                       stdout=subprocess.DEVNULL, check=True)
        if seed == 42:
            for name in ("invoices.csv", "payments.csv", "operations_tracker.csv", "expected_exceptions.json"):
                if (folder / name).read_bytes() != (FIXTURES / name).read_bytes():
                    raise ValueError(f"Published seed 42 differs in {name}")
        expected = json.loads((folder / "expected_exceptions.json").read_text())["exceptions"]
        if Counter(e["type"] for e in expected) != Counter(e["type"] for e in test_recall.load_expected()):
            raise ValueError(f"Category counts changed for seed {seed}")
        with patch.object(reconcile, "FIXTURES", folder), patch.object(reconcile, "OUTPUT", folder):
            test_recall.run_engine()
        with open(folder / "exceptions.csv", newline="") as stream:
            misses, extra = test_recall.match_ground_truth(expected, list(csv.DictReader(stream)))
        return len(expected) - len(misses), len(expected), len(extra)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["seed", "detected", "seeded", "unexplained", "result"])
    failures = 0
    for seed in range(1, 101):
        counts = check_seed(seed)
        passed = counts == (33, 33, 0)
        writer.writerow([seed, *counts, "PASS" if passed else "FAIL"])
        failures += int(not passed)
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())
