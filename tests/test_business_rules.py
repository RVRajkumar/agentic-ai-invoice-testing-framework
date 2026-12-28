
import pytest

from agent.decision_engine import decide_invoice


# --------------------------------------------------
# Core business rule tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "amount, po_exists, three_way_match, confidence, expected",
    [
        (800, True, True, 0.9, "APPROVE"),
        (1000, True, True, 0.9, "APPROVE"),
        (2000, True, True, 0.9, "HOLD"),
        (800, False, True, 0.9, "ESCALATE"),
        (800, True, True, 0.5, "ESCALATE"),
        (800, True, False, 0.9, "HOLD"),
    ],
)
def test_invoice_decision_rules(
    amount,
    po_exists,
    three_way_match,
    confidence,
    expected,
):
    invoice = {
        "amount": amount,
        "po_exists": po_exists,
        "three_way_match": three_way_match,
        "confidence": confidence,
    }

    assert decide_invoice(invoice) == expected


# --------------------------------------------------
# Confidence threshold tests
# --------------------------------------------------

def test_confidence_at_threshold_is_accepted():
    invoice = {
        "amount": 800,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 0.7,
    }

    assert decide_invoice(invoice) == "APPROVE"


def test_invalid_confidence_above_one():
    invoice = {
        "amount": 800,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 1.5,
    }

    assert decide_invoice(invoice) == "ESCALATE"


# --------------------------------------------------
# Amount boundary tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "amount, expected",
    [
        (999.99, "APPROVE"),
        (1000.01, "HOLD"),
    ],
)
def test_amount_boundary_values(amount, expected):
    invoice = {
        "amount": amount,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 0.9,
    }

    assert decide_invoice(invoice) == expected


# --------------------------------------------------
# Confidence boundary tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "confidence, expected",
    [
        (0.0, "ESCALATE"),
        (0.69, "ESCALATE"),
        (0.70, "APPROVE"),
        (0.71, "APPROVE"),
        (1.0, "APPROVE"),
        (-0.01, "ESCALATE"),
        (1.01, "ESCALATE"),
    ],
)
def test_confidence_boundary_values(confidence, expected):
    invoice = {
        "amount": 800,
        "po_exists": True,
        "three_way_match": True,
        "confidence": confidence,
    }

    assert decide_invoice(invoice) == expected


# --------------------------------------------------
# Invalid invoice input tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "invoice",
    [
        None,
        [],
        "invalid",
    ],
)
def test_invalid_invoice_input(invoice):
    with pytest.raises(ValueError):
        decide_invoice(invoice)


# --------------------------------------------------
# Missing required field tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "missing_field",
    [
        "amount",
        "po_exists",
        "three_way_match",
        "confidence",
    ],
)
def test_missing_required_field(missing_field):
    invoice = {
        "amount": 800,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 0.9,
    }

    invoice.pop(missing_field)

    with pytest.raises(ValueError):
        decide_invoice(invoice)


# --------------------------------------------------
# Invalid amount tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "amount",
    [
        "800",
        None,
        True,
        -100,
        float("inf"),
        float("nan"),
    ],
)
def test_invalid_invoice_amount(amount):
    invoice = {
        "amount": amount,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 0.9,
    }

    with pytest.raises(ValueError):
        decide_invoice(invoice)


# --------------------------------------------------
# Invalid boolean field tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "field",
    [
        "po_exists",
        "three_way_match",
    ],
)
def test_boolean_fields_must_be_actual_booleans(field):
    invoice = {
        "amount": 800,
        "po_exists": True,
        "three_way_match": True,
        "confidence": 0.9,
    }

    invoice[field] = "False"

    with pytest.raises(ValueError):
        decide_invoice(invoice)
