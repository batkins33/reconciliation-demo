"""Exception taxonomy: maps a detected pattern to severity, explanation,
and a suggested action. Kept separate from matching logic (reconcile.py)
so the taxonomy can be extended/reused across future reconciliation jobs
without touching the matching engine."""

TAXONOMY = {
    "unreadable_amount": ("High", "Unreadable amount.", "Correct the amount and rerun the comparison."),
    "unreadable_date": ("High", "Unreadable date.", "Supply a valid YYYY-MM-DD date and rerun."),
    "formatted_amount": ("Low", "Formatted amount normalized for comparison.", "Verify US currency and grouping conventions."),
    "duplicate_invoice": ("High", "Same invoice ID appears more than once in the invoice source.", "Deduplicate source file before billing."),
    "missing_payment": ("High", "Invoice is marked sent but no corresponding payment record exists.", "Confirm receivable status with the customer."),
    "payment_without_invoice": ("High", "A payment references an invoice ID that does not exist in the invoice source.", "Locate the missing invoice or correct the reference."),
    "partial_payment": ("Medium", "Payment amount is less than the invoiced amount.", "Confirm whether a balance remains outstanding."),
    "overpayment": ("Medium", "Payment amount exceeds the invoiced amount.", "Confirm whether a credit or refund is owed."),
    "id_typo": ("Low", "Customer ID differs between sources by more than formatting -- likely a data-entry error.", "Normalize/correct the identifier at the source."),
    "date_out_of_window": ("Low", "Payment date falls well outside the expected window relative to the invoice date.", "Verify the payment date was recorded correctly."),
    "amount_mismatch": ("Medium", "Invoiced amount and operationally-approved amount disagree.", "Confirm which figure is authoritative before billing."),
    "blank_identifier": ("High", "A required identifier is missing on one or more records.", "Backfill the identifier before this record can reconcile."),
    "cancelled_still_billed": ("High", "Work is marked cancelled in operations but an invoice was still issued.", "Review for credit/void; possible billing error."),
    "missing_from_operations": ("Medium", "Invoice exists with no corresponding record in the operations tracker.", "Confirm the work was actually performed and logged."),
}


def classify(exc_type, **fields):
    severity, explanation, action = TAXONOMY[exc_type]
    return {"type": exc_type, "severity": severity, "explanation": explanation,
            "suggested_action": action, **fields}
