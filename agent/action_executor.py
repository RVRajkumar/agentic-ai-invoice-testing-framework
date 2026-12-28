import math


class ActionExecutor:
    """Execute invoice decisions using simulated business systems."""

    VALID_DECISIONS = {"APPROVE", "HOLD", "ESCALATE"}

    def __init__(self, payment_api):
        self.payment_api = payment_api
        self.review_tasks = []
        self.escalations = []

    def _validate_invoice(self, invoice):
        """Validate invoice data before executing an action."""

        if not isinstance(invoice, dict):
            raise ValueError("Invoice must be a dictionary.")

        required_fields = ("invoice_number", "amount")

        for field in required_fields:
            if field not in invoice:
                raise ValueError(
                    f"Invoice is missing required field: {field}"
                )

        invoice_number = invoice["invoice_number"]
        amount = invoice["amount"]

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
                "Invoice amount must be a finite, non-negative number."
            )

    def execute(self, invoice, decision):
        """Execute the action associated with an invoice decision."""

        # Validate decision
        if decision not in self.VALID_DECISIONS:
            raise ValueError(
                f"Unsupported decision: {decision}"
            )

        # Validate invoice
        self._validate_invoice(invoice)

        invoice_number = invoice["invoice_number"]
        amount = invoice["amount"]

        if decision == "APPROVE":
            result = self.payment_api.create_payment(
                invoice_number,
                amount,
            )

            if not isinstance(result, dict):
                raise RuntimeError(
                    "Payment API returned an invalid response."
                )

            if not isinstance(result.get("success"), bool):
                raise RuntimeError(
                    "Payment API response is missing a valid success status."
                )

            return {
                "action": "CREATE_PAYMENT",
                **result,
            }

        if decision == "HOLD":
            task = {
                "invoice_number": invoice_number,
                "amount": amount,
                "status": "OPEN",
            }

            self.review_tasks.append(task)

            return {
                "action": "CREATE_REVIEW_TASK",
                "success": True,
                "task": task,
            }

        if decision == "ESCALATE":
            escalation = {
                "invoice_number": invoice_number,
                "status": "OPEN",
            }

            self.escalations.append(escalation)

            return {
                "action": "ESCALATE",
                "success": True,
                "escalation": escalation,
                "supplier_email_sent": False,
            }