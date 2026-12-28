
import agent.invoice_agent as invoice_agent_module

from agent.invoice_agent import process_invoice


def create_test_data(
    amount=800,
    po_number="PO-101",
    confidence=0.95,
):
    raw_invoice = {
        "supplier": "ABC Supplies",
        "invoice_number": "INV-1001",
        "amount": amount,
        "tax": 80,
        "po_number": po_number,
        "confidence": confidence,
    }

    purchase_order = {
        "po_number": "PO-101",
        "amount": 800,
    }

    goods_receipt = {
        "po_number": "PO-101",
        "amount": 800,
    }

    return raw_invoice, purchase_order, goods_receipt


# --------------------------------------------------
# Existing business scenario tests
# --------------------------------------------------

def test_clean_invoice_is_approved():
    invoice, po, receipt = create_test_data()

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "APPROVE"
    assert len(result["trace"]) == 4
    assert result["trace"][3]["stage"] == "ACT"
    assert result["action_result"]["success"] is True
    assert result["action_result"]["action"] == "CREATE_PAYMENT"


def test_missing_po_is_escalated():
    invoice, _, receipt = create_test_data()

    result = process_invoice(invoice, None, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["action_result"]["action"] == "ESCALATE"
    assert result["action_result"]["supplier_email_sent"] is False


def test_high_value_invoice_is_held():
    invoice, po, receipt = create_test_data(amount=2000)

    po["amount"] = 2000
    receipt["amount"] = 2000

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "HOLD"


def test_low_confidence_invoice_is_escalated():
    invoice, po, receipt = create_test_data(confidence=0.55)

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"


def test_extraction_failure_is_escalated():
    invoice, po, receipt = create_test_data()
    del invoice["invoice_number"]

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "INVOICE_EXTRACTION_FAILED"
    assert result["trace"][0]["status"] == "FAILED"


def test_amount_mismatch_is_not_approved():
    invoice, po, receipt = create_test_data()

    invoice["amount"] = 900

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "HOLD"
    assert result["reason"] == "INVOICE_AMOUNT_MISMATCH"


# --------------------------------------------------
# Confidence validation tests
# --------------------------------------------------

def test_negative_confidence_is_escalated():
    invoice, po, receipt = create_test_data(confidence=-0.2)

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"


def test_confidence_above_one_is_escalated():
    invoice, po, receipt = create_test_data(confidence=1.5)

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"


def test_none_confidence_is_handled():
    invoice, po, receipt = create_test_data(confidence=None)

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"


# --------------------------------------------------
# Invalid invoice input tests
# --------------------------------------------------

def test_invalid_invoice_input_type_is_handled():
    result = process_invoice(
        12345,
        {"po_number": "PO-101", "amount": 800},
        {"po_number": "PO-101", "amount": 800},
    )

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "INVOICE_EXTRACTION_FAILED"
    assert result["trace"][0]["status"] == "FAILED"


def test_empty_invoice_dictionary_is_escalated():
    result = process_invoice(
        {},
        {"po_number": "PO-101", "amount": 800},
        {"po_number": "PO-101", "amount": 800},
    )

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "INVOICE_EXTRACTION_FAILED"


# --------------------------------------------------
# Action executor failure tests
# --------------------------------------------------

class FailingActionExecutor:
    def execute(self, invoice, decision):
        raise RuntimeError("Payment service unavailable")


def test_action_executor_failure_is_handled():
    invoice, po, receipt = create_test_data()

    result = process_invoice(
        invoice,
        po,
        receipt,
        action_executor=FailingActionExecutor(),
    )

    assert result["decision"] == "APPROVE"
    assert result["action_result"]["success"] is False
    assert result["trace"][-1]["stage"] == "ACT"
    assert result["trace"][-1]["status"] == "FAILED"


class InvalidActionExecutor:
    def execute(self, invoice, decision):
        return None


def test_invalid_action_response_is_handled():
    invoice, po, receipt = create_test_data()

    result = process_invoice(
        invoice,
        po,
        receipt,
        action_executor=InvalidActionExecutor(),
    )

    assert result["decision"] == "APPROVE"
    assert result["action_result"]["success"] is False
    assert result["trace"][-1]["status"] == "FAILED"


class IncompleteActionExecutor:
    def execute(self, invoice, decision):
        return {"success": True}


def test_incomplete_action_response_is_handled():
    invoice, po, receipt = create_test_data()

    result = process_invoice(
        invoice,
        po,
        receipt,
        action_executor=IncompleteActionExecutor(),
    )

    assert result["action_result"]["success"] is False
    assert result["trace"][-1]["status"] == "FAILED"


# --------------------------------------------------
# Matching engine failure tests
# --------------------------------------------------

def test_matching_engine_exception_is_handled(monkeypatch):
    invoice, po, receipt = create_test_data()

    def failing_match(*args):
        raise RuntimeError("Matching service unavailable")

    monkeypatch.setattr(
        invoice_agent_module,
        "match_invoice",
        failing_match,
    )

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "MATCHING_FAILED"
    assert result["action_result"] is None
    assert result["trace"][-1]["stage"] == "MATCH"
    assert result["trace"][-1]["status"] == "FAILED"


def test_invalid_matching_response_is_handled(monkeypatch):
    invoice, po, receipt = create_test_data()

    monkeypatch.setattr(
        invoice_agent_module,
        "match_invoice",
        lambda *args: None,
    )

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "MATCHING_FAILED"
    assert result["action_result"] is None
    assert result["trace"][-1]["stage"] == "MATCH"
    assert result["trace"][-1]["status"] == "FAILED"


# --------------------------------------------------
# Decision engine failure tests
# --------------------------------------------------

def test_decision_engine_exception_is_handled(monkeypatch):
    invoice, po, receipt = create_test_data()

    def failing_decision(*args):
        raise RuntimeError("Decision engine unavailable")

    monkeypatch.setattr(
        invoice_agent_module,
        "decide_invoice",
        failing_decision,
    )

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "DECISION_FAILED"
    assert result["action_result"] is None
    assert result["trace"][-1]["stage"] == "DECIDE"
    assert result["trace"][-1]["status"] == "FAILED"


def test_invalid_decision_response_is_handled(monkeypatch):
    invoice, po, receipt = create_test_data()

    monkeypatch.setattr(
        invoice_agent_module,
        "decide_invoice",
        lambda *args: "INVALID_DECISION",
    )

    result = process_invoice(invoice, po, receipt)

    assert result["decision"] == "ESCALATE"
    assert result["reason"] == "DECISION_FAILED"
    assert result["action_result"] is None
    assert result["trace"][-1]["stage"] == "DECIDE"
    assert result["trace"][-1]["status"] == "FAILED"
