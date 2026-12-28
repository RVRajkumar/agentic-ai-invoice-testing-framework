
def match_invoice(invoice, purchase_order, goods_receipt):
    """
    Compare invoice, purchase order and goods receipt.

    Validate input structures before performing three-way matching.
    """

    # Validate invoice
    if not isinstance(invoice, dict):
        raise ValueError("Invoice must be a dictionary.")

    # Validate purchase order
    if purchase_order is not None and not isinstance(purchase_order, dict):
        raise ValueError("Purchase order must be a dictionary or None.")

    # Validate goods receipt
    if goods_receipt is not None and not isinstance(goods_receipt, dict):
        raise ValueError("Goods receipt must be a dictionary or None.")

    # Validate required invoice fields
    required_fields = ("po_number", "amount")

    for field in required_fields:
        if field not in invoice:
            raise ValueError(f"Invoice is missing required field: {field}")

    # Validate purchase order availability and fields
    if purchase_order is None:
        return {
            "matched": False,
            "reason": "PURCHASE_ORDER_NOT_FOUND",
        }

    for field in required_fields:
        if field not in purchase_order:
            raise ValueError(
                f"Purchase order is missing required field: {field}"
            )

    # Validate goods receipt availability and fields
    if goods_receipt is None:
        return {
            "matched": False,
            "reason": "GOODS_RECEIPT_NOT_FOUND",
        }

    for field in required_fields:
        if field not in goods_receipt:
            raise ValueError(
                f"Goods receipt is missing required field: {field}"
            )

    # Three-way matching
    if invoice["po_number"] != purchase_order["po_number"]:
        return {
            "matched": False,
            "reason": "PO_NUMBER_MISMATCH",
        }

    if invoice["amount"] != purchase_order["amount"]:
        return {
            "matched": False,
            "reason": "INVOICE_AMOUNT_MISMATCH",
        }

    if purchase_order["po_number"] != goods_receipt["po_number"]:
        return {
            "matched": False,
            "reason": "GOODS_RECEIPT_PO_MISMATCH",
        }

    if purchase_order["amount"] != goods_receipt["amount"]:
        return {
            "matched": False,
            "reason": "GOODS_RECEIPT_AMOUNT_MISMATCH",
        }

    return {
        "matched": True,
        "reason": "THREE_WAY_MATCH_SUCCESS",
    }
