
import re
from decimal import Decimal, InvalidOperation


def normalize_value(value):
    """
    Normalize values to make basic formatting differences comparable.
    """

    if value is None:
        return ""

    value = str(value).lower().strip()

    # Remove currency symbols, commas and extra spaces.
    value = re.sub(r"[₹$€£,]", "", value)
    value = re.sub(r"\s+", " ", value)

    # Normalize numeric values without floating-point precision loss.
    try:
        number = Decimal(value)

        if not number.is_finite():
            return value

        normalized = format(number.normalize(), "f")

        if "." in normalized:
            normalized = normalized.rstrip("0").rstrip(".")

        return normalized

    except InvalidOperation:
        return value



def value_exists_in_text(normalized_text, normalized_value):
    """
    Check whether a value exists as a complete token,
    rather than as part of another value.
    """

    if not normalized_value:
        return False

    if re.fullmatch(r"\d+(?:\.\d+)?", normalized_value):
        pattern = (
            rf"(?<![\w.]){re.escape(normalized_value)}"
            rf"(?!\w|\.\d)"
        )

        return re.search(pattern, normalized_text) is not None

    pattern = (
        rf"(?<!\w){re.escape(normalized_value)}(?!\w)"
    )

    return re.search(pattern, normalized_text) is not None


def detect_hallucinations(raw_text, extracted_invoice):
    """
    Identify extracted invoice values that are not supported
    by the original invoice text.
    """

    if not isinstance(raw_text, str):
        raise ValueError("Original invoice text must be a string.")

    if not isinstance(extracted_invoice, dict):
        raise ValueError("Extracted invoice must be a dictionary.")

    if not raw_text.strip():
        raise ValueError("Original invoice text cannot be empty.")

    source_text = normalize_value(raw_text)

    unsupported_fields = []

    for field, value in extracted_invoice.items():

        # Ignore missing or empty values.
        if value is None or value == "":
            continue

        # Avoid treating unexpected structured values as valid fields.
        if isinstance(value, (dict, list, tuple, set)):
            unsupported_fields.append({
                "field": field,
                "value": value,
                "reason": "Extracted value has an unsupported data type."
            })
            continue

        normalized_value = normalize_value(value)

        if not value_exists_in_text(source_text, normalized_value):
            unsupported_fields.append({
                "field": field,
                "value": value,
                "reason": (
                    "Extracted value not found in original invoice text."
                )
            })

    return {
        "has_hallucinations": len(unsupported_fields) > 0,
        "unsupported_fields": unsupported_fields
    }
