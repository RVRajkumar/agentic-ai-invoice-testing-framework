
import math


class MockPaymentAPI:
    """Simulate payment creation without real transactions."""

    def __init__(self):
        self.payments = {}

    def _validate_payment(self, invoice_number, amount):
        """Validate payment inputs before processing."""

        if (
            not isinstance(invoice_number, str)
            or not invoice_number.strip()
        ):
            raise ValueError(
                "Invoice number must be a non-empty string."
            )

        if (
            not isinstance(amount, (int, float))
            or isinstance(amount, bool)
            or not math.isfinite(amount)
            or amount < 0
        ):
            raise ValueError(
                "Payment amount must be a finite, non-negative number."
            )

    def create_payment(self, invoice_number, amount):
        """Create a payment while preventing duplicate transactions."""

        # Validate before accessing or modifying payment records.
        self._validate_payment(invoice_number, amount)

        # Prevent a second payment for the same invoice.
        if invoice_number in self.payments:
            return {
                "success": False,
                "reason": "DUPLICATE_PAYMENT",
            }

        payment_id = f"PAY-{len(self.payments) + 1}"

        self.payments[invoice_number] = {
            "payment_id": payment_id,
            "amount": amount,
        }

        return {
            "success": True,
            "payment_id": payment_id,
            "amount": amount,
        }
