import json
import pytest

from agent.invoice_extractor import extract_invoice


INVOICE_TEXT = """
ABC Technologies
Invoice Number: INV-1001
Amount: 850
Tax: 85
Purchase Order: PO-101
"""


def mock_llm_response(monkeypatch, response):
    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        lambda prompt: json.dumps(response),
    )


def test_llm_hallucinated_po_number_is_rejected(monkeypatch):
    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-999",
    }

    mock_llm_response(monkeypatch, response)

    with pytest.raises(
        ValueError,
        match="Extracted field 'po_number' does not match the source invoice",
    ):
        extract_invoice(INVOICE_TEXT)


def test_llm_missing_required_field_is_rejected(monkeypatch):
    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": None,
    }

    mock_llm_response(monkeypatch, response)

    with pytest.raises(
        ValueError,
        match="Missing required invoice fields",
    ):
        extract_invoice(INVOICE_TEXT)


def test_llm_hallucinated_invoice_number_is_rejected(monkeypatch):
    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-9999",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    with pytest.raises(
        ValueError,
        match="Extracted field 'invoice_number' does not match the source invoice",
    ):
        extract_invoice(INVOICE_TEXT)


def test_llm_hallucinated_amount_is_rejected(monkeypatch):
    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 9999,
        "tax": 85,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    with pytest.raises(
        ValueError,
        match="Extracted field 'amount' does not match the source invoice",
    ):
        extract_invoice(INVOICE_TEXT)


def test_llm_hallucinated_tax_is_rejected(monkeypatch):
    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 999,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    with pytest.raises(
        ValueError,
        match="Extracted field 'tax' does not match the source invoice",
    ):
        extract_invoice(INVOICE_TEXT)
