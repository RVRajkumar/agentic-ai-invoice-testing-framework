
from agent.invoice_agent import process_invoice
from agent.action_executor import ActionExecutor
from api.mock_payment_api import MockPaymentAPI
from utils.qa_pipeline import evaluate_invoice_result
import utils.qa_pipeline as qa_pipeline_module

def build_invoice(invoice_number="INV-QA-001", amount=500.0):
    return {
        "supplier": "ABC Supplies",
        "invoice_number": invoice_number,
        "amount": amount,
        "tax": 50.0,
        "po_number": "PO-001",
        "confidence": 0.95,
    }


def build_purchase_order(amount=500.0):
    return {
        "po_number": "PO-001",
        "amount": amount,
    }


def build_goods_receipt(amount=500.0):
    return {
        "po_number": "PO-001",
        "amount": amount,
    }


def test_approved_invoice_has_valid_qa_report():
    executor = ActionExecutor(MockPaymentAPI())

    result = process_invoice(
        build_invoice(),
        build_purchase_order(),
        build_goods_receipt(),
        action_executor=executor,
    )

    report = evaluate_invoice_result(result, "INV-QA-001")

    assert report["trace_validation"]["valid"] is True
    assert report["decision"] == "APPROVE"
    assert report["status"] == "PASSED"
    assert report["defects"] == []


def test_duplicate_payment_is_reported():
    executor = ActionExecutor(MockPaymentAPI())
    invoice = build_invoice()

    first_result = process_invoice(
        invoice,
        build_purchase_order(),
        build_goods_receipt(),
        action_executor=executor,
    )

    second_result = process_invoice(
        invoice,
        build_purchase_order(),
        build_goods_receipt(),
        action_executor=executor,
    )

    report = evaluate_invoice_result(second_result, "INV-QA-001")

    assert first_result["action_result"]["success"] is True
    assert second_result["action_result"]["success"] is False
    assert report["status"] == "FAILED"
    assert report["defects"][0]["reason"] == "DUPLICATE_PAYMENT"


def test_mismatched_invoice_creates_review_task():
    executor = ActionExecutor(MockPaymentAPI())

    result = process_invoice(
        build_invoice(amount=700.0),
        build_purchase_order(amount=500.0),
        build_goods_receipt(amount=500.0),
        action_executor=executor,
    )

    report = evaluate_invoice_result(result, "INV-QA-001")

    assert result["decision"] == "HOLD"
    assert report["trace_validation"]["valid"] is True
    assert report["status"] == "PASSED"


def test_missing_purchase_order_is_escalated():
    executor = ActionExecutor(MockPaymentAPI())

    result = process_invoice(
        build_invoice(),
        None,
        None,
        action_executor=executor,
    )

    report = evaluate_invoice_result(result, "INV-QA-001")
  

    assert result["decision"] == "ESCALATE"
    assert report["trace_validation"]["valid"] is True
    assert report["status"] == "PASSED"


def test_invalid_agent_result_fails_gracefully():
    report = evaluate_invoice_result(None, "INV-QA-001")

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False


def test_missing_trace_fails_qa():
    agent_result = {
        "decision": "APPROVE",
        "action_result": {"success": True},
    }

    report = evaluate_invoice_result(
        agent_result,
        "INV-QA-001",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False
    assert report["trace_validation"]["errors"] == [
        "Trace cannot be empty."
    ]


def test_malformed_trace_fails_qa():
    agent_result = {
        "decision": "APPROVE",
        "action_result": {"success": True},
        "trace": [
            {"stage": "EXTRACT", "status": "SUCCESS"},
            "INVALID EVENT",
        ],
    }

    report = evaluate_invoice_result(
        agent_result,
        "INV-QA-001",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False

    assert any(
        "must be a dictionary" in error
        for error in report["trace_validation"]["errors"]
    )

def test_multiple_trace_errors_are_preserved_in_qa_report():
    agent_result = {
        "decision": "APPROVE",
        "action_result": {"success": True},
        "trace": [
            {"stage": "EXTRACT", "status": "SUCCESS"},
            {"stage": "MATCH", "status": "PENDING"},
            {
                "stage": "DECIDE",
                "status": "SUCCESS",
            },
            {
                "stage": "ACT",
                "status": "SUCCESS",
                "action": "CREATE_PAYMENT",
            },
        ],
    }

    report = evaluate_invoice_result(
        agent_result,
        "INV-QA-001",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False

    errors = report["trace_validation"]["errors"]

    assert any("MATCH" in error for error in errors)
    assert any("DECIDE" in error for error in errors)


def test_hallucination_detection_passes_for_supported_values():
    agent_result = {
        "decision": "APPROVE",
        "invoice": {
            "supplier": "ABC Supplies",
            "invoice_number": "INV-1001",
            "amount": 500.0,
            "tax": 50.0,
            "po_number": "PO-001",
        },
        "original_invoice_text": (
            "Supplier: ABC Supplies. "
            "Invoice Number: INV-1001. "
            "Amount: 500. "
            "Tax: 50. "
            "PO Number: PO-001."
        ),
        "action_result": {
            "action": "CREATE_PAYMENT",
            "success": True,
        },
        "trace": [
            {
                "stage": "EXTRACT",
                "status": "SUCCESS",
            },
            {
                "stage": "MATCH",
                "status": "SUCCESS",
            },
            {
                "stage": "DECIDE",
                "status": "SUCCESS",
                "decision": "APPROVE",
            },
            {
                "stage": "ACT",
                "status": "SUCCESS",
                "action": "CREATE_PAYMENT",
            },
        ],
    }

    report = evaluate_invoice_result(agent_result, "INV-1001")

    assert report["trace_validation"]["valid"] is True
    assert report["hallucination_detection"]["status"] == "PASSED"
    assert report["hallucination_detection"]["result"]["has_hallucinations"] is False
    assert report["status"] == "PASSED"
    assert report["defects"] == []


def test_hallucinated_value_fails_qa_report():
    agent_result = {
        "decision": "APPROVE",
        "invoice": {
            "supplier": "ABC Supplies",
            "invoice_number": "INV-1001",
            "amount": 900.0,
            "tax": 50.0,
            "po_number": "PO-001",
        },
        "original_invoice_text": (
            "Supplier: ABC Supplies. "
            "Invoice Number: INV-1001. "
            "Amount: 500. "
            "Tax: 50. "
            "PO Number: PO-001."
        ),
        "action_result": {"action": "CREATE_PAYMENT"},
        "trace": [
            {"stage": "EXTRACT", "status": "SUCCESS"},
            {"stage": "MATCH", "status": "SUCCESS"},
            {"stage": "DECIDE", "decision": "APPROVE"},
            {"stage": "ACT", "status": "SUCCESS"},
        ],
    }

    report = evaluate_invoice_result(agent_result, "INV-1001")

    assert report["hallucination_detection"]["status"] == "FAILED"
    assert report["status"] == "FAILED"

    assert any(
        defect["reason"] == "UNSUPPORTED_EXTRACTED_VALUE"
        and defect["field"] == "amount"
        for defect in report["defects"]
    )


def test_dictionary_invoice_skips_hallucination_detection():
    executor = ActionExecutor(MockPaymentAPI())

    result = process_invoice(
        build_invoice(),
        build_purchase_order(),
        build_goods_receipt(),
        action_executor=executor,
    )

    report = evaluate_invoice_result(result, "INV-QA-001")

    assert report["hallucination_detection"]["status"] == "SKIPPED"
    assert report["status"] == "PASSED"



def test_qa_pipeline_handles_non_dictionary_agent_result():
    report = evaluate_invoice_result(
        agent_result="invalid",
        invoice_number="INV-TEST",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False


def test_qa_pipeline_handles_invalid_trace_type():
    agent_result = {
        "decision": "APPROVE",
        "trace": "invalid trace",
        "action_result": {},
    }

    report = evaluate_invoice_result(
        agent_result,
        "INV-TEST",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False


def test_qa_pipeline_handles_invalid_action_result_type():
    agent_result = {
        "decision": "APPROVE",
        "trace": [],
        "action_result": "invalid action result",
    }

    report = evaluate_invoice_result(
        agent_result,
        "INV-TEST",
    )

    assert report["status"] == "FAILED"
    assert report["trace_validation"]["valid"] is False


def test_qa_pipeline_handles_hallucination_detector_exception(monkeypatch):
    agent_result = {
        "decision": "APPROVE",
        "invoice": {
            "supplier": "ABC Supplies",
            "invoice_number": "INV-1001",
            "amount": 500.0,
            "tax": 50.0,
            "po_number": "PO-001",
        },
        "original_invoice_text": "Supplier: ABC Supplies",
        "action_result": {},
        "trace": [],
    }

    def failing_detector(*args):
        raise RuntimeError("Hallucination detector unavailable")

    monkeypatch.setattr(
        qa_pipeline_module,
        "detect_hallucinations",
        failing_detector,
    )

    report = evaluate_invoice_result(agent_result, "INV-1001")

    assert report["status"] == "FAILED"
    assert report["hallucination_detection"]["status"] == "FAILED"


def test_qa_pipeline_handles_invalid_hallucination_response(monkeypatch):
    agent_result = {
        "decision": "APPROVE",
        "invoice": {
            "supplier": "ABC Supplies",
            "invoice_number": "INV-1001",
            "amount": 500.0,
            "tax": 50.0,
            "po_number": "PO-001",
        },
        "original_invoice_text": "Supplier: ABC Supplies",
        "action_result": {},
        "trace": [],
    }

    monkeypatch.setattr(
        qa_pipeline_module,
        "detect_hallucinations",
        lambda *args: None,
    )

    report = evaluate_invoice_result(agent_result, "INV-1001")

    assert report["status"] == "FAILED"
    assert report["hallucination_detection"]["status"] == "FAILED"