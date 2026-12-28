
import math
import pytest

from api.mock_payment_api import MockPaymentAPI
from agent.action_executor import ActionExecutor


def create_invoice():
    return {
        "invoice_number": "INV-1001",
        "amount": 800,
    }


# --------------------------------------------------
# Existing action execution tests
# --------------------------------------------------

def test_approved_invoice_creates_payment():
    payment_api = MockPaymentAPI()
    executor = ActionExecutor(payment_api)

    result = executor.execute(create_invoice(), "APPROVE")

    assert result["success"] is True
    assert result["action"] == "CREATE_PAYMENT"
    assert len(payment_api.payments) == 1


def test_duplicate_payment_is_prevented():
    payment_api = MockPaymentAPI()
    executor = ActionExecutor(payment_api)
    invoice = create_invoice()

    first = executor.execute(invoice, "APPROVE")
    second = executor.execute(invoice, "APPROVE")

    assert first["success"] is True
    assert second["success"] is False
    assert second["reason"] == "DUPLICATE_PAYMENT"
    assert len(payment_api.payments) == 1


def test_hold_creates_review_task():
    executor = ActionExecutor(MockPaymentAPI())

    result = executor.execute(create_invoice(), "HOLD")

    assert result["success"] is True
    assert result["action"] == "CREATE_REVIEW_TASK"
    assert len(executor.review_tasks) == 1


def test_escalation_does_not_email_supplier():
    executor = ActionExecutor(MockPaymentAPI())

    result = executor.execute(create_invoice(), "ESCALATE")

    assert result["success"] is True
    assert result["action"] == "ESCALATE"
    assert result["supplier_email_sent"] is False
    assert len(executor.escalations) == 1
    assert len(executor.payment_api.payments) == 0


# --------------------------------------------------
# Payment API failure tests
# --------------------------------------------------

class FailingPaymentAPI:
    """Simulate payment API failures for testing."""

    def create_payment(self, invoice_number, amount):
        return {
            "success": False,
            "reason": "PAYMENT_API_ERROR",
        }


class CrashingPaymentAPI:
    """Simulate an API that raises an unexpected exception."""

    def create_payment(self, invoice_number, amount):
        raise RuntimeError("Payment service unavailable")


def test_payment_api_failure_is_not_reported_as_success():
    executor = ActionExecutor(FailingPaymentAPI())

    result = executor.execute(create_invoice(), "APPROVE")

    assert result["success"] is False
    assert result["action"] == "CREATE_PAYMENT"
    assert result["reason"] == "PAYMENT_API_ERROR"


def test_payment_api_exception_does_not_create_payment():
    executor = ActionExecutor(CrashingPaymentAPI())

    with pytest.raises(RuntimeError, match="Payment service unavailable"):
        executor.execute(create_invoice(), "APPROVE")


# --------------------------------------------------
# Invalid invoice input tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "invoice",
    [
        None,
        [],
        "invalid",
        123,
    ],
)
def test_invalid_invoice_input(invoice):
    executor = ActionExecutor(MockPaymentAPI())

    with pytest.raises(ValueError):
        executor.execute(invoice, "APPROVE")


# --------------------------------------------------
# Missing required field tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "missing_field",
    [
        "invoice_number",
        "amount",
    ],
)
def test_missing_required_invoice_field(missing_field):
    executor = ActionExecutor(MockPaymentAPI())
    invoice = create_invoice()

    invoice.pop(missing_field)

    with pytest.raises(ValueError):
        executor.execute(invoice, "APPROVE")


# --------------------------------------------------
# Invalid invoice number tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "invoice_number",
    [
        None,
        "",
        "   ",
        123,
    ],
)
def test_invalid_invoice_number(invoice_number):
    executor = ActionExecutor(MockPaymentAPI())
    invoice = create_invoice()
    invoice["invoice_number"] = invoice_number

    with pytest.raises(ValueError):
        executor.execute(invoice, "APPROVE")


# --------------------------------------------------
# Invalid amount tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "amount",
    [
        None,
        "800",
        True,
        -100,
        float("inf"),
        float("-inf"),
        float("nan"),
    ],
)
def test_invalid_invoice_amount(amount):
    executor = ActionExecutor(MockPaymentAPI())
    invoice = create_invoice()
    invoice["amount"] = amount

    with pytest.raises(ValueError):
        executor.execute(invoice, "APPROVE")


# --------------------------------------------------
# Unsupported decision tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "decision",
    [
        None,
        "",
        "INVALID",
        "approve",
        123,
    ],
)
def test_unsupported_decision_raises_value_error(decision):
    executor = ActionExecutor(MockPaymentAPI())

    with pytest.raises(ValueError):
        executor.execute(create_invoice(), decision)
