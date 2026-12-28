
from api.mock_payment_api import MockPaymentAPI
from agent.action_executor import ActionExecutor
from agent.invoice_agent import process_invoice


def create_test_data(
    invoice_number="INV-2001",
    amount=800,
    confidence=0.95,
):
    invoice = {
        "supplier": "ABC Supplies",
        "invoice_number": invoice_number,
        "amount": amount,
        "tax": 80,
        "po_number": "PO-201",
        "confidence": confidence,
    }

    purchase_order = {
        "po_number": "PO-201",
        "amount": amount,
    }

    goods_receipt = {
        "po_number": "PO-201",
        "amount": amount,
    }

    return invoice, purchase_order, goods_receipt


def test_agent_executes_approved_payment():
    payment_api = MockPaymentAPI()
    executor = ActionExecutor(payment_api)
    invoice, po, receipt = create_test_data()

    result = process_invoice(invoice, po, receipt, executor)

    assert result["decision"] == "APPROVE"
    assert result["action_result"]["success"] is True
    assert len(payment_api.payments) == 1
    assert result["trace"][-1]["stage"] == "ACT"
    assert result["trace"][-1]["status"] == "SUCCESS"


def test_agent_prevents_duplicate_payment_across_runs():
    payment_api = MockPaymentAPI()
    executor = ActionExecutor(payment_api)
    invoice, po, receipt = create_test_data()

    first = process_invoice(invoice, po, receipt, executor)
    second = process_invoice(invoice, po, receipt, executor)

    assert first["action_result"]["success"] is True
    assert second["decision"] == "APPROVE"
    assert second["action_result"]["success"] is False
    assert second["action_result"]["reason"] == "DUPLICATE_PAYMENT"
    assert second["trace"][-1]["status"] == "FAILED"
    assert len(payment_api.payments) == 1


def test_agent_holds_invoice_and_creates_review_task():
    executor = ActionExecutor(MockPaymentAPI())
    invoice, po, receipt = create_test_data(amount=2000)

    result = process_invoice(invoice, po, receipt, executor)

    assert result["decision"] == "HOLD"
    assert result["action_result"]["action"] == "CREATE_REVIEW_TASK"
    assert len(executor.review_tasks) == 1
    assert result["trace"][-1]["status"] == "SUCCESS"


def test_agent_escalates_without_payment():
    payment_api = MockPaymentAPI()
    executor = ActionExecutor(payment_api)
    invoice, _, receipt = create_test_data()

    result = process_invoice(invoice, None, receipt, executor)

    assert result["decision"] == "ESCALATE"
    assert result["action_result"]["action"] == "ESCALATE"
    assert result["action_result"]["supplier_email_sent"] is False
    assert len(payment_api.payments) == 0
    assert len(executor.escalations) == 1
