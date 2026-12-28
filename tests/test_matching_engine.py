
import pytest

from agent.matching_engine import match_invoice


def create_records():
    invoice = {
        "po_number": "PO-101",
        "amount": 800,
    }

    purchase_order = {
        "po_number": "PO-101",
        "amount": 800,
    }

    goods_receipt = {
        "po_number": "PO-101",
        "amount": 800,
    }

    return invoice, purchase_order, goods_receipt


def test_successful_three_way_match():
    invoice, po, receipt = create_records()

    result = match_invoice(invoice, po, receipt)

    assert result["matched"] is True
    assert result["reason"] == "THREE_WAY_MATCH_SUCCESS"


def test_missing_purchase_order():
    invoice, _, receipt = create_records()

    result = match_invoice(invoice, None, receipt)

    assert result["matched"] is False
    assert result["reason"] == "PURCHASE_ORDER_NOT_FOUND"


def test_missing_goods_receipt():
    invoice, po, _ = create_records()

    result = match_invoice(invoice, po, None)

    assert result["matched"] is False
    assert result["reason"] == "GOODS_RECEIPT_NOT_FOUND"


def test_invoice_po_number_mismatch():
    invoice, po, receipt = create_records()
    invoice["po_number"] = "PO-999"

    result = match_invoice(invoice, po, receipt)

    assert result["matched"] is False
    assert result["reason"] == "PO_NUMBER_MISMATCH"


def test_invoice_amount_mismatch():
    invoice, po, receipt = create_records()
    invoice["amount"] = 900

    result = match_invoice(invoice, po, receipt)

    assert result["matched"] is False
    assert result["reason"] == "INVOICE_AMOUNT_MISMATCH"


def test_goods_receipt_po_mismatch():
    invoice, po, receipt = create_records()
    receipt["po_number"] = "PO-999"

    result = match_invoice(invoice, po, receipt)

    assert result["matched"] is False
    assert result["reason"] == "GOODS_RECEIPT_PO_MISMATCH"


def test_goods_receipt_amount_mismatch():
    invoice, po, receipt = create_records()
    receipt["amount"] = 900

    result = match_invoice(invoice, po, receipt)

    assert result["matched"] is False
    assert result["reason"] == "GOODS_RECEIPT_AMOUNT_MISMATCH"


@pytest.mark.parametrize(
    "invoice, po, receipt",
    [
        (None, {"po_number": "PO-101", "amount": 800},
         {"po_number": "PO-101", "amount": 800}),
        ("invalid", {"po_number": "PO-101", "amount": 800},
         {"po_number": "PO-101", "amount": 800}),
        ({"po_number": "PO-101", "amount": 800}, "invalid",
         {"po_number": "PO-101", "amount": 800}),
        ({"po_number": "PO-101", "amount": 800},
         {"po_number": "PO-101", "amount": 800}, "invalid"),
    ],
)
def test_invalid_input_types(invoice, po, receipt):
    with pytest.raises(ValueError):
        match_invoice(invoice, po, receipt)


@pytest.mark.parametrize(
    "invoice, po, receipt",
    [
        ({"po_number": "PO-101"}, {"po_number": "PO-101", "amount": 800},
         {"po_number": "PO-101", "amount": 800}),
        ({"po_number": "PO-101", "amount": 800}, {"amount": 800},
         {"po_number": "PO-101", "amount": 800}),
        ({"po_number": "PO-101", "amount": 800},
         {"po_number": "PO-101", "amount": 800}, {"amount": 800}),
    ],
)
def test_missing_required_fields(invoice, po, receipt):
    with pytest.raises(ValueError):
        match_invoice(invoice, po, receipt)
