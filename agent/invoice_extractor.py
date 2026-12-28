import json
import math
import re

from utils.pdf_extractor import extract_text_from_pdf
from agent.llm_client import generate_response


REQUIRED_FIELDS = [
    "supplier",
    "invoice_number",
    "amount",
    "tax",
    "po_number",
]

STRING_FIELDS = [
    "supplier",
    "invoice_number",
    "po_number",
]

NUMERIC_FIELDS = [
    "amount",
    "tax",
]


FIELD_LABELS = {
    "supplier": [
        "supplier name",
        "vendor name",
        "supplier",
        "vendor",
        "seller",
    ],
    "invoice_number": [
        "invoice number",
        "invoice no",
        "invoice #",
        "invoice id",
        "invoice reference",
        "bill number",
        "bill no",
        "bill #",
        "invoice",
        "bill",
    ],
    "amount": [
        "invoice value",
        "invoice amount",
        "total amount",
        "grand total",
        "subtotal",
        "amount",
        "total",
    ],
    "tax": [
        "tax amount",
        "gst amount",
        "vat amount",
        "tax",
        "gst",
        "vat",
    ],
    "po_number": [
        "purchase order number",
        "purchase order reference",
        "purchase order",
        "po reference",
        "po number",
        "po no",
        "po #",
        "order reference",
        "referencing po",
    ],
}


def validate_invoice(invoice):
    """Validate and return the required structured invoice fields."""

    if not isinstance(invoice, dict):
        raise ValueError("Extracted invoice must be a dictionary.")

    missing_fields = [
        field
        for field in REQUIRED_FIELDS
        if field not in invoice or invoice[field] is None or invoice[field] == ""
    ]

    if missing_fields:
        raise ValueError(
            f"Missing required invoice fields: {missing_fields}"
        )

    # Validate string fields.
    for field in STRING_FIELDS:
        value = invoice[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Invoice field '{field}' must be a non-empty string."
            )

    # Validate numeric fields.
    for field in NUMERIC_FIELDS:
        value = invoice[field]

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(
                f"Invoice field '{field}' must be a finite, non-negative number."
            )

    return {
        field: invoice[field]
        for field in REQUIRED_FIELDS
    }


def normalize_numeric_value(value):
    """
    Normalize numeric values for comparison.

    Examples:
    850       -> 850.0
    850.00    -> 850.0
    $850.00   -> 850.0
    1,250.00  -> 1250.0
    """

    cleaned_value = re.sub(r"[^\d.\-]", "", str(value))

    try:
        return float(cleaned_value)
    except ValueError:
        return None




def find_field_value_in_source(raw_invoice, field):
    """
    Find source values using field labels and natural-language references.

    Supports:
    - Multi-word supplier names
    - Common invoice and PO label variations
    - PO Number, PO No, PO #, PO Reference, PO Ref
    - Purchase Order Number, Purchase Order Reference
    - Currency symbols and thousands separators
    - Same-line fields separated by | or ;
    - Natural-language invoice references
    - Explicitly missing PO references
    """

    labels = sorted(
        FIELD_LABELS[field],
        key=len,
        reverse=True,
    )

    # Detect statements indicating that a PO reference is absent.
    if field == "po_number":
        negative_po_patterns = [
            r"\bno\s+(?:purchase\s+order|po)\s+"
            r"(?:number|reference|ref)?\s*"
            r"(?:is\s+)?(?:provided|available|present|mentioned)\b",

            r"\b(?:purchase\s+order|po)\s+"
            r"(?:number|reference|ref)?\s*"
            r"(?:is\s+)?(?:missing|not\s+provided|not\s+available)\b",

            r"\bwithout\s+(?:a\s+)?"
            r"(?:purchase\s+order|po)\b",
        ]

        for pattern in negative_po_patterns:
            if re.search(pattern, raw_invoice, re.IGNORECASE):
                return None

    # Split invoice lines by separators to support same-line fields.
    segments = []

    for line in raw_invoice.splitlines():
        segments.extend(re.split(r"[|;]", line))

    # Explicit PO label matching.
    # Run before generic labels to avoid matching the label itself
    # as the identifier.
    if field == "po_number":
        po_label_patterns = [
            # PO Number: PO-101
            # PO No: PO-101
            # PO #: PO-101
            # PO Reference: PO-101
            # PO Ref: PO-101
            r"\bPO\s+"
            r"(?:Number|No\.?|Reference|Ref\.?)\s*[:#\-]?\s*"
            r"(PO[-\s]?[A-Z0-9][A-Z0-9/\-]*)",

            r"\bPO\s*#\s*[:#\-]?\s*"
            r"(PO[-\s]?[A-Z0-9][A-Z0-9/\-]*)",

            # Purchase Order: PO-101
            # Purchase Order Number: PO-101
            # Purchase Order Reference: PO-101
            r"\bPurchase\s+Order"
            r"(?:\s+(?:Number|No\.?|Reference|Ref\.?))?"
            r"\s*[:#\-]?\s*"
            r"(PO[-\s]?[A-Z0-9][A-Z0-9/\-]*)",

            # PO Number: 101
            # PO Reference: 101
            r"\bPO\s+"
            r"(?:Number|No\.?|Reference|Ref\.?)\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/\-]*)",

            # Purchase Order: 101
            # Purchase Order Reference: 101
            r"\bPurchase\s+Order"
            r"(?:\s+(?:Number|No\.?|Reference|Ref\.?))?"
            r"\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/\-]*)",
        ]

        for segment in segments:
            segment = segment.strip()

            for pattern in po_label_patterns:
                match = re.search(
                    pattern,
                    segment,
                    re.IGNORECASE,
                )

                if match:
                    identifier = match.group(1).strip(".,;:")

                    if identifier.lower() not in {
                        "number",
                        "no",
                        "reference",
                        "ref",
                        "is",
                        "missing",
                        "not",
                    }:
                        return identifier

    # Generic field-label matching.
    for segment in segments:
        segment = segment.strip()

        for label in labels:
            pattern = (
                r"(?<!\w)"
                + re.escape(label)
                + r"(?!\w)"
                + r"\s*[:#\-]?\s*"
                r"(.+?)"
                + r"(?=$)"
            )

            match = re.search(
                pattern,
                segment,
                re.IGNORECASE,
            )

            if not match:
                continue

            value = match.group(1).strip()

            # Remove trailing punctuation.
            value = value.strip(" \t\r\n:;,.|")

            if not value:
                continue

            # Supplier names may contain multiple words.
            if field == "supplier":
                value = re.split(
                    r"\s+(?:issued\s+invoice|invoice\s+number|"
                    r"invoice\s+no|invoice\s+#|invoice|"
                    r"amount|tax|gst|vat|purchase\s+order|"
                    r"po\s+number|po\s+reference|po\s+ref|po\s+#)\b",
                    value,
                    maxsplit=1,
                    flags=re.IGNORECASE,
                )[0].strip(" \t\r\n:;,.|")

                if value:
                    return value

            # Extract invoice or PO identifiers.
            elif field in ("invoice_number", "po_number"):

                if field == "po_number":
                    # Prefer complete PO identifiers such as PO-101.
                    po_identifier_match = re.search(
                        r"\bPO[-\s]+[A-Z0-9][A-Z0-9/\-]*\b",
                        segment,
                        re.IGNORECASE,
                    )

                    if po_identifier_match:
                        return po_identifier_match.group(0).replace(
                            " ", ""
                        ).strip(".,;:")

                    # Support dotted PO notation.
                    dotted_po_match = re.search(
                        r"\bP\.O\.\s*[-:#]?\s*"
                        r"[A-Z0-9][A-Z0-9/\-]*\b",
                        segment,
                        re.IGNORECASE,
                    )

                    if dotted_po_match:
                        return dotted_po_match.group(0).strip(
                            ".,;:"
                        )

                identifier_match = re.search(
                    r"\b[A-Z0-9][A-Z0-9/\-]*\b",
                    value,
                    re.IGNORECASE,
                )

                if not identifier_match:
                    continue

                identifier = identifier_match.group(0)

                invalid_values = {
                    "for",
                    "with",
                    "issued",
                    "referencing",
                    "amount",
                    "is",
                    "was",
                    "provided",
                    "available",
                    "missing",
                    "not",
                    "number",
                    "no",
                    "reference",
                    "ref",
                }

                if identifier.lower() in invalid_values:
                    continue

                return identifier

            # Extract numeric values for amount and tax.
            elif field in NUMERIC_FIELDS:
                numeric_match = re.search(
                    r"[$₹]?\s*([\d,]+(?:\.\d+)?)",
                    value,
                )

                if numeric_match:
                    return numeric_match.group(1)

    # Natural-language invoice number fallback.
    if field == "invoice_number":
        patterns = [
            r"\binvoice\s+(?:number|no|#|id)\s*[:#\-]?\s*"
            r"([A-Z0-9][A-Z0-9/\-]*)",

            r"\b(?:invoice|bill)\s+"
            r"([A-Z0-9][A-Z0-9/\-]*)",
        ]

        for pattern in patterns:
            match = re.search(
                pattern,
                raw_invoice,
                re.IGNORECASE,
            )

            if match:
                return match.group(1).strip(".,;:")

    # Natural-language PO number fallback.
    if field == "po_number":
        # Preserve the PO prefix in the matched identifier.
        match = re.search(
            r"\bPO[-\s]+[A-Z0-9][A-Z0-9/\-]*\b",
            raw_invoice,
            re.IGNORECASE,
        )

        if match:
            return match.group(0).replace(" ", "").strip(".,;:")

        # Support dotted PO notation.
        match = re.search(
            r"\bP\.O\.\s*[-:#]?\s*"
            r"([A-Z0-9][A-Z0-9/\-]*)\b",
            raw_invoice,
            re.IGNORECASE,
        )

        if match:
            return "PO-" + match.group(1).strip(".,;:")

        # Support PO labels with numeric or alphanumeric values.
        # Includes Number, No, Reference, and Ref variations.
        match = re.search(
            r"\b(?:purchase\s+order|po)\s*"
            r"(?:number|no\.?|reference|ref\.?|#)?\s*"
            r"[:#\-]?\s*"
            r"(PO[-\s]?[A-Z0-9][A-Z0-9/\-]*|"
            r"[A-Z0-9][A-Z0-9/\-]*)\b",
            raw_invoice,
            re.IGNORECASE,
        )

        if match:
            identifier = match.group(1).strip(".,;:")

            if identifier.lower() not in {
                "number",
                "no",
                "reference",
                "ref",
                "is",
                "missing",
                "not",
            }:
                return identifier.replace(" ", "")

    # Numeric fallback for natural-language invoice text.
    if field in NUMERIC_FIELDS:
        label_pattern = "|".join(
            re.escape(label)
            for label in labels
        )

        match = re.search(
            r"\b(?:"
            + label_pattern
            + r")\b\s*[:#\-]?\s*"
            r"[$₹]?\s*([\d,]+(?:\.\d+)?)",
            raw_invoice,
            re.IGNORECASE,
        )

        if match:
            return match.group(1)

    return None


def validate_extracted_values_against_source(invoice, raw_invoice):
    """
    Verify extracted values against their corresponding source values.

    Reject extracted values that cannot be grounded in the invoice text.
    """

    # Validate PO first so missing PO references produce
    # a meaningful error instead of an invoice-number error.
    for field in ["po_number", "invoice_number"]:

        source_value = find_field_value_in_source(
            raw_invoice,
            field,
        )

        if source_value is None:
            if field == "po_number":
                raise ValueError(
                    "PO number was not found in invoice text."
                )

            raise ValueError(
                f"Source field '{field}' could not be located in invoice text."
            )

        extracted_value = invoice[field].strip()
        source_value = source_value.strip()

        # Normalize case and surrounding punctuation.
        extracted_value = extracted_value.strip(".,;:").lower()
        source_value = source_value.strip(".,;:").lower()

        if field == "po_number":
            extracted_value = extracted_value.replace(" ", "")
            source_value = source_value.replace(" ", "")

        if extracted_value != source_value:
            raise ValueError(
                f"Extracted field '{field}' does not match the source invoice."
            )

    # Validate amount and tax.
    for field in NUMERIC_FIELDS:

        source_value = find_field_value_in_source(
            raw_invoice,
            field,
        )

        if source_value is None:
            raise ValueError(
                f"Source field '{field}' could not be located in invoice text."
            )

        extracted_value = normalize_numeric_value(invoice[field])
        source_numeric_value = normalize_numeric_value(source_value)

        if extracted_value != source_numeric_value:
            raise ValueError(
                f"Extracted field '{field}' does not match the source invoice."
            )

    # Validate supplier.
    supplier = invoice["supplier"].strip().lower()

    source_supplier = find_field_value_in_source(
        raw_invoice,
        "supplier",
    )

    if source_supplier:
        if supplier != source_supplier.strip().lower():
            raise ValueError(
                "Extracted field 'supplier' does not match the source invoice."
            )

    elif supplier not in raw_invoice.lower():
        raise ValueError(
            "Extracted field 'supplier' was not found in invoice text."
        )


def extract_invoice(raw_invoice):
    """
    Extract structured invoice fields from either a dictionary
    or raw invoice text.
    """

    # Path 1: Dictionary-based extraction.
    if isinstance(raw_invoice, dict):
        return validate_invoice(raw_invoice)

    # Path 2: LLM-based extraction from raw text.
    if isinstance(raw_invoice, str):

        if not raw_invoice.strip():
            raise ValueError("Invoice text cannot be empty.")

        prompt = f"""
You are a strict invoice data extraction assistant.

Extract the following fields from the invoice text:
- supplier
- invoice_number
- amount
- tax
- po_number

Rules:
1. Return only a valid JSON object. Do not include markdown or explanations.
2. Use exactly these field names:
   supplier, invoice_number, amount, tax, po_number
3. supplier, invoice_number, and po_number must be JSON strings.
4. amount and tax must be JSON numbers, not strings.
5. Never put quotes around numeric values.
6. Preserve the exact values found in the invoice.
7. Do not calculate, modify, or invent any values.
8. If a field cannot be found, use null.
9. Ensure the JSON follows the required data types.

Example output:
{{
    "supplier": "ABC Technologies",
    "invoice_number": "INV-1001",
    "amount": 850,
    "tax": 85,
    "po_number": "PO-101"
}}

Invoice text:
{raw_invoice}
"""

        response = generate_response(prompt)

        try:
            extracted_invoice = json.loads(response)
        except (json.JSONDecodeError, TypeError) as error:
            raise ValueError(
                "LLM returned an invalid JSON invoice response."
            ) from error

        validated_invoice = validate_invoice(extracted_invoice)

        validate_extracted_values_against_source(
            validated_invoice,
            raw_invoice,
        )

        return validated_invoice

    raise ValueError(
        "Invoice input must be either a dictionary or raw invoice text."
    )


def extract_invoice_from_pdf(pdf_path):
    """
    Extract structured invoice data from a PDF file.
    """

    raw_text = extract_text_from_pdf(pdf_path)

    return extract_invoice(raw_text)
