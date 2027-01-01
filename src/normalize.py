"""Normalization helpers shared by the reconciliation engine."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation


def normalize_id(value):
    """Uppercase, strip whitespace, and collapse punctuation so 'c-0187',
    ' C0187 ', and 'C_0187' all compare equal. Does NOT fix transposed or
    substituted characters -- those are real discrepancies, not formatting
    noise, and should surface as exceptions rather than being silently
    merged."""
    if value is None:
        return ""
    return re.sub(r"[^A-Z0-9]", "", str(value).upper().strip())


# US export convention. Validate grouping before removing separators.
_AMOUNT = re.compile(r"[+-]?\$?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?")


def parse_amount(value):
    raw = str(value).strip()
    if not _AMOUNT.fullmatch(raw):
        return None
    try:
        return Decimal(raw.replace("$", "").replace(",", "")).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def parse_date(value):
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        return None


def edit_distance_le(a, b, max_dist=2):
    """True if normalized strings a/b are within max_dist edits (cheap
    Levenshtein) and are not already an exact match. Used to catch typos
    that normalization alone can't fix."""
    if a == b:
        return False
    if abs(len(a) - len(b)) > max_dist:
        return False
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1] <= max_dist
