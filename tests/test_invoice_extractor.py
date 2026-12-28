
import json
import pytest

from agent.invoice_extractor import (
    extract_invoice,
    extract_invoice_from_pdf,
)


def create_invoice():
    return {
        "supplier": "ABC Supplies",
        "invoice_number": "INV-1001",
        "amount": 800,
        "tax": 80,
        "po_number": "PO-101",
    }


def test_extract_valid_invoice():
    raw_invoice = create_invoice()

    result = extract_invoice(raw_invoice)

    assert result == raw_invoice


def test_missing_invoice_number():
    raw_invoice = create_invoice()
    raw_invoice.pop("invoice_number")

    with pytest.raises(ValueError, match="Missing required invoice fields"):
        extract_invoice(raw_invoice)


def test_missing_purchase_order_reference():
    raw_invoice = create_invoice()
    raw_invoice["po_number"] = ""

    with pytest.raises(ValueError, match="Missing required invoice fields"):
        extract_invoice(raw_invoice)


def test_extractor_rejects_missing_supplier():
    invoice = create_invoice()
    invoice.pop("supplier")

    with pytest.raises(ValueError):
        extract_invoice(invoice)


def test_extractor_rejects_missing_invoice_number():
    invoice = create_invoice()
    invoice.pop("invoice_number")

    with pytest.raises(ValueError):
        extract_invoice(invoice)


def test_extractor_rejects_none_input():
    with pytest.raises(ValueError):
        extract_invoice(None)


def test_extractor_rejects_empty_input():
    with pytest.raises(ValueError):
        extract_invoice({})


def test_extract_invoice_from_raw_text(monkeypatch):
    raw_text = (
        "ABC Technologies issued invoice INV-1001 "
        "for amount 850, tax 85, referencing PO-101."
    )

    mock_response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    def mock_generate_response(prompt):
        return json.dumps(mock_response)

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_generate_response,
    )

    result = extract_invoice(raw_text)

    assert result == mock_response


def test_extract_invoice_rejects_empty_text():
    with pytest.raises(ValueError, match="Invoice text cannot be empty"):
        extract_invoice("   ")


def test_extract_invoice_rejects_invalid_llm_json(monkeypatch):
    def mock_generate_response(prompt):
        return "This is not valid JSON"

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_generate_response,
    )

    with pytest.raises(ValueError, match="invalid JSON"):
        extract_invoice("Sample invoice text")


def test_extract_invoice_rejects_missing_llm_fields(monkeypatch):
    mock_response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
    }

    def mock_generate_response(prompt):
        return json.dumps(mock_response)

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_generate_response,
    )

    with pytest.raises(ValueError, match="Missing required invoice fields"):
        extract_invoice("Sample invoice text")


def test_extract_invoice_from_pdf(monkeypatch):
    mock_invoice = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-2001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    def mock_pdf_extraction(pdf_path):
        return "ABC Technologies invoice INV-2001, amount 850, tax 85, PO-101"

    def mock_llm_response(prompt):
        return json.dumps(mock_invoice)

    monkeypatch.setattr(
        "agent.invoice_extractor.extract_text_from_pdf",
        mock_pdf_extraction,
    )

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_llm_response,
    )

    result = extract_invoice_from_pdf("sample_invoice.pdf")

    assert result == mock_invoice


def test_pdf_invoice_is_processed_successfully(monkeypatch):
    from agent.invoice_agent import process_invoice

    invoice = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-2001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    original_text = (
        "ABC Technologies invoice INV-2001 "
        "amount 850 tax 85 PO-101"
    )

    def mock_pdf_text_extraction(pdf_path):
        return original_text

    def mock_generate_response(prompt):
        return json.dumps(invoice)

    monkeypatch.setattr(
        "agent.invoice_agent.extract_text_from_pdf",
        mock_pdf_text_extraction,
    )

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_generate_response,
    )

    po = {"po_number": "PO-101", "amount": 850}
    receipt = {"po_number": "PO-101", "amount": 850}

    result = process_invoice(
        "sample_invoice.pdf",
        po,
        receipt,
        confidence=0.95,
    )

    assert result["decision"] == "APPROVE"
    assert result["invoice"] == invoice
    assert result["original_invoice_text"] == original_text
    assert len(result["trace"]) == 4
    assert result["action_result"]["success"] is True


@pytest.mark.parametrize(
    "field",
    ["supplier", "invoice_number", "po_number"],
)
@pytest.mark.parametrize(
    "invalid_value",
    [None, "", "   "],
)
def test_rejects_empty_string_fields(field, invalid_value):
    invoice = create_invoice()
    invoice[field] = invalid_value

    with pytest.raises(ValueError):
        extract_invoice(invoice)


@pytest.mark.parametrize(
    "field",
    ["amount", "tax"],
)
@pytest.mark.parametrize(
    "invalid_value",
    [
        None,
        "",
        "800",
        True,
        -100,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_rejects_invalid_numeric_fields(field, invalid_value):
    invoice = create_invoice()
    invoice[field] = invalid_value

    with pytest.raises(ValueError):
        extract_invoice(invoice)


@pytest.mark.parametrize(
    "field",
    ["supplier", "invoice_number", "po_number"],
)
@pytest.mark.parametrize(
    "invalid_value",
    [123, [], {}],
)
def test_rejects_invalid_string_field_types(field, invalid_value):
    invoice = create_invoice()
    invoice[field] = invalid_value

    with pytest.raises(ValueError):
        extract_invoice(invoice)


def test_zero_amount_and_tax_are_valid():
    invoice = create_invoice()
    invoice["amount"] = 0
    invoice["tax"] = 0

    result = extract_invoice(invoice)

    assert result["amount"] == 0
    assert result["tax"] == 0


def test_extra_invoice_fields_are_ignored():
    invoice = create_invoice()
    invoice["currency"] = "INR"
    invoice["unexpected_field"] = "extra"

    result = extract_invoice(invoice)

    assert "currency" not in result
    assert "unexpected_field" not in result
    assert len(result) == 5


@pytest.mark.parametrize(
    "llm_response",
    [
        "",
        "not json",
        "null",
        "[]",
        '"invoice"',
        "123",
    ],
)
def test_rejects_unexpected_llm_responses(monkeypatch, llm_response):
    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        lambda prompt: llm_response,
    )

    with pytest.raises(ValueError):
        extract_invoice("Sample invoice text")


def test_llm_runtime_error_propagates(monkeypatch):
    def mock_generate_response(prompt):
        raise RuntimeError("Ollama unavailable")

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        mock_generate_response,
    )

    with pytest.raises(RuntimeError, match="Ollama unavailable"):
        extract_invoice("Sample invoice text")


def test_pdf_extraction_returns_empty_text(monkeypatch):
    monkeypatch.setattr(
        "agent.invoice_extractor.extract_text_from_pdf",
        lambda pdf_path: "",
    )

    with pytest.raises(ValueError, match="Invoice text cannot be empty"):
        extract_invoice_from_pdf("sample_invoice.pdf")


def test_pdf_extraction_error_propagates(monkeypatch):
    def mock_pdf_extraction(pdf_path):
        raise RuntimeError("PDF extraction failed")

    monkeypatch.setattr(
        "agent.invoice_extractor.extract_text_from_pdf",
        mock_pdf_extraction,
    )

    with pytest.raises(RuntimeError, match="PDF extraction failed"):
        extract_invoice_from_pdf("sample_invoice.pdf")


def test_llm_hallucinated_po_number_is_rejected(monkeypatch):
    raw_text = (
        "ABC Technologies issued invoice INV-1001 "
        "for amount 850 and tax 85."
        " No purchase order reference is provided."
    )

    mock_response = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-1001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-999",
    }

    monkeypatch.setattr(
        "agent.invoice_extractor.generate_response",
        lambda prompt: json.dumps(mock_response),
    )

    with pytest.raises(
        ValueError,
        match="PO number was not found in invoice text",
    ):
        extract_invoice(raw_text)