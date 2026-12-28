
import pytest

from api.mock_payment_api import MockPaymentAPI


def test_successful_payment_creation():
    payment_api = MockPaymentAPI()

    result = payment_api.create_payment("INV-1001", 800)

    assert result["success"] is True
    assert result["payment_id"] == "PAY-1"
    assert result["amount"] == 800

    assert payment_api.payments == {
        "INV-1001": {
            "payment_id": "PAY-1",
            "amount": 800,
        }
    }


def test_duplicate_payment_is_prevented():
    payment_api = MockPaymentAPI()

    first = payment_api.create_payment("INV-1001", 800)
    second = payment_api.create_payment("INV-1001", 800)

    assert first["success"] is True
    assert second["success"] is False
    assert second["reason"] == "DUPLICATE_PAYMENT"
    assert len(payment_api.payments) == 1


def test_different_invoices_receive_unique_payment_ids():
    payment_api = MockPaymentAPI()

    first = payment_api.create_payment("INV-1001", 800)
    second = payment_api.create_payment("INV-1002", 500)

    assert first["payment_id"] == "PAY-1"
    assert second["payment_id"] == "PAY-2"
    assert len(payment_api.payments) == 2


def test_zero_amount_payment_is_allowed():
    payment_api = MockPaymentAPI()

    result = payment_api.create_payment("INV-1001", 0)

    assert result["success"] is True
    assert result["amount"] == 0


@pytest.mark.parametrize(
    "invoice_number",
    [
        None,
        "",
        "   ",
        123,
        [],
    ],
)
def test_invalid_invoice_number_is_rejected(invoice_number):
    payment_api = MockPaymentAPI()

    with pytest.raises(ValueError):
        payment_api.create_payment(invoice_number, 800)

    assert len(payment_api.payments) == 0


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
def test_invalid_payment_amount_is_rejected(amount):
    payment_api = MockPaymentAPI()

    with pytest.raises(ValueError):
        payment_api.create_payment("INV-1001", amount)

    assert len(payment_api.payments) == 0


def test_invalid_payment_does_not_consume_payment_id():
    payment_api = MockPaymentAPI()

    with pytest.raises(ValueError):
        payment_api.create_payment("INV-1001", -100)

    result = payment_api.create_payment("INV-1002", 500)

    assert result["payment_id"] == "PAY-1"
