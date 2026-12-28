import json
import pytest

from agent.invoice_extractor import extract_invoice


def mock_llm_response(monkeypatch, response):
    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        lambda prompt: json.dumps(response),
    )


def test_invoice_amount_with_currency_symbol(monkeypatch):
    invoice_text = """
    Supplier: ABC Technologies
    Invoice Number: INV-1001
    Amount: $850.00
    Tax: $85.00
    Purchase Order: PO-101
    """

    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850.00,
        "tax": 85.00,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    result = extract_invoice(invoice_text)

    assert result["amount"] == 850.00
    assert result["tax"] == 85.00


def test_invoice_number_using_invoice_no_label(monkeypatch):
    invoice_text = """
    Supplier: ABC Technologies
    Invoice No: INV-1001
    Amount: 850
    Tax: 85
    PO Number: PO-101
    """

    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    result = extract_invoice(invoice_text)

    assert result["invoice_number"] == "INV-1001"


def test_invoice_po_number_using_hash_label(monkeypatch):
    invoice_text = """
    Supplier: ABC Technologies
    Invoice Number: INV-1001
    Amount: 850
    Tax: 85
    PO #: PO-101
    """

    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    result = extract_invoice(invoice_text)

    assert result["po_number"] == "PO-101"


def test_invoice_amount_with_thousands_separator(monkeypatch):
    invoice_text = """
    Supplier: ABC Technologies
    Invoice Number: INV-1001
    Amount: 1,250.00
    Tax: 125.00
    Purchase Order: PO-101
    """

    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 1250.00,
        "tax": 125.00,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    result = extract_invoice(invoice_text)

    assert result["amount"] == 1250.00
    assert result["tax"] == 125.00


def test_invoice_fields_on_same_line(monkeypatch):
    invoice_text = """
    Supplier: ABC Technologies | Invoice Number: INV-1001
    Amount: 850 | Tax: 85 | Purchase Order: PO-101
    """

    response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    mock_llm_response(monkeypatch, response)

    result = extract_invoice(invoice_text)

    assert result["supplier"] == "ABC Technologies"
    assert result["invoice_number"] == "INV-1001"
    assert result["amount"] == 850
    assert result["tax"] == 85
    assert result["po_number"] == "PO-101"
