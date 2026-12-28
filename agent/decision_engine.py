
import math


CONFIDENCE_THRESHOLD = 0.7
AUTO_APPROVAL_LIMIT = 1000.0


def decide_invoice(invoice):
    """
    Decide whether an invoice should be approved, held, or escalated.

    Business rules:
    - Invalid input: raise ValueError.
    - Invalid confidence: ESCALATE.
    - Missing purchase order: ESCALATE.
    - Confidence below threshold: ESCALATE.
    - Failed three-way match: HOLD.
    - Amount within auto-approval limit: APPROVE.
    - Amount above auto-approval limit: HOLD.
    """

    # Validate invoice input
    if not isinstance(invoice, dict):
        raise ValueError("Invoice must be a dictionary.")

    # Validate required fields
    required_fields = (
        "amount",
        "po_exists",
        "three_way_match",
        "confidence",
    )

    for field in required_fields:
        if field not in invoice:
            raise ValueError(
                f"Invoice is missing required field: {field}"
            )

    amount = invoice["amount"]
    po_exists = invoice["po_exists"]
    three_way_match = invoice["three_way_match"]
    confidence = invoice["confidence"]

    # Validate amount
    if (
        not isinstance(amount, (int, float))
        or isinstance(amount, bool)
        or not math.isfinite(amount)
        or amount < 0
    ):
        raise ValueError("Invoice amount must be a finite, non-negative number.")

    # Validate boolean fields
    if not isinstance(po_exists, bool):
        raise ValueError("po_exists must be a boolean.")

    if not isinstance(three_way_match, bool):
        raise ValueError("three_way_match must be a boolean.")

    # Validate confidence
    if (
        not isinstance(confidence, (int, float))
        or isinstance(confidence, bool)
        or not math.isfinite(confidence)
        or not 0 <= confidence <= 1
    ):
        return "ESCALATE"

    # Business decision rules
    if not po_exists:
        return "ESCALATE"

    if confidence < CONFIDENCE_THRESHOLD:
        return "ESCALATE"

    if not three_way_match:
        return "HOLD"

    if amount <= AUTO_APPROVAL_LIMIT:
        return "APPROVE"

    return "HOLD"
