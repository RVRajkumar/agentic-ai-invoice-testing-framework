import pytest

from utils.hallucination_detector import (
    detect_hallucinations,
    normalize_value,
    value_exists_in_text,
)


def test_detect_hallucinations_when_all_values_are_supported():

    raw_text = (
        "ABC Technologies Invoice INV-2001 "
        "Amount 850 Tax 85 PO-101"
    )

    extracted_invoice = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-2001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    result = detect_hallucinations(raw_text, extracted_invoice)

    assert result["has_hallucinations"] is False
    assert result["unsupported_fields"] == []


def test_detect_hallucinations_when_values_are_unsupported():

    raw_text = (
        "ABC Technologies Invoice INV-2001 Amount 850"
    )

    extracted_invoice = {
        "supplier": "ABC Technologies",
        "invoice_number": "INV-2001",
        "amount": 850,
        "tax": 85,
        "po_number": "PO-101",
    }

    result = detect_hallucinations(raw_text, extracted_invoice)

    assert result["has_hallucinations"] is True

    unsupported_field_names = [
        item["field"] for item in result["unsupported_fields"]
    ]

    assert "tax" in unsupported_field_names
    assert "po_number" in unsupported_field_names


def test_detect_hallucinations_ignores_empty_values():

    raw_text = "ABC Technologies Invoice INV-2001"

    extracted_invoice = {
        "supplier": "ABC Technologies",
        "tax": None,
    }

    result = detect_hallucinations(raw_text, extracted_invoice)

    assert result["has_hallucinations"] is False


def test_detect_hallucinations_rejects_invalid_input():

    with pytest.raises(ValueError):
        detect_hallucinations("", {"supplier": "ABC"})


def test_detect_hallucinations_rejects_non_dictionary_invoice():

    with pytest.raises(ValueError):
        detect_hallucinations("ABC Technologies", "invalid")


def test_large_numeric_values_are_normalized():
    assert normalize_value("12345678901234567890.00") == (
        "12345678901234567890"
    )


def test_decimal_values_are_normalized():
    assert normalize_value("850.00") == "850"


def test_numeric_partial_match_is_rejected():
    assert value_exists_in_text("amount 8500", "850") is False


def test_numeric_complete_match_is_accepted():
    assert value_exists_in_text("amount 850", "850") is True


def test_complete_word_match_is_accepted():
    assert value_exists_in_text(
        "supplier ABC Supplies",
        "ABC"
    ) is True


def test_partial_word_match_is_rejected():
    assert value_exists_in_text(
        "supplier XABCD Supplies",
        "ABC"
    ) is False



def test_structured_extracted_value_is_reported():
    result = detect_hallucinations(
        "Supplier: ABC Supplies",
        {
            "supplier": "ABC Supplies",
            "metadata": {"source": "unknown"},
        },
    )

    assert result["has_hallucinations"] is True
    assert result["unsupported_fields"][0]["field"] == "metadata"


def test_empty_extracted_value_is_skipped():
    result = detect_hallucinations(
        "Supplier: ABC Supplies",
        {
            "supplier": "ABC Supplies",
            "invoice_number": "",
            "tax": None,
        },
    )

    assert result["has_hallucinations"] is False
