from utils.defect_reporter import generate_defect_report


def test_successful_workflow_has_no_defects():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {"stage": "MATCH", "status": "SUCCESS"},
        {"stage": "DECIDE", "decision": "APPROVE"},
        {
            "stage": "ACT",
            "status": "SUCCESS",
            "action": "CREATE_PAYMENT",
        },
    ]

    result = generate_defect_report(
        invoice_number="INV-1001",
        decision="APPROVE",
        action_result={
            "action": "CREATE_PAYMENT",
            "success": True,
        },
        trace=trace,
    )

    assert result["status"] == "PASSED"
    assert result["defects"] == []


def test_duplicate_payment_failure():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {"stage": "MATCH", "status": "SUCCESS"},
        {"stage": "DECIDE", "decision": "APPROVE"},
        {
            "stage": "ACT",
            "status": "FAILED",
            "action": "CREATE_PAYMENT",
            "reason": "DUPLICATE_PAYMENT",
        },
    ]

    result = generate_defect_report(
        invoice_number="INV-1001",
        decision="APPROVE",
        action_result={
            "action": "CREATE_PAYMENT",
            "success": False,
            "reason": "DUPLICATE_PAYMENT",
        },
        trace=trace,
    )

    assert result["status"] == "FAILED"
    assert result["defects"][0]["reason"] == "DUPLICATE_PAYMENT"
    assert "idempotency" in result["defects"][0]["recommendation"]


def test_extraction_failure():
    trace = [
        {
            "stage": "EXTRACT",
            "status": "FAILED",
            "reason": "MISSING_INVOICE_NUMBER",
        }
    ]

    result = generate_defect_report(
        invoice_number="UNKNOWN",
        decision="ESCALATE",
        action_result={},
        trace=trace,
    )

    assert result["status"] == "FAILED"
    assert result["defects"][0]["stage"] == "EXTRACT"


def test_multiple_failures_are_reported():
    trace = [
        {
            "stage": "MATCH",
            "status": "FAILED",
            "reason": "MATCH_ENGINE_ERROR",
        },
        {
            "stage": "ACT",
            "status": "FAILED",
            "reason": "PAYMENT_API_ERROR",
        },
    ]

    result = generate_defect_report(
        invoice_number="INV-1002",
        decision="HOLD",
        action_result={
            "action": "CREATE_REVIEW_TASK",
            "success": False,
        },
        trace=trace,
    )

    assert result["status"] == "FAILED"
    assert len(result["defects"]) == 2



def test_report_handles_invalid_trace_type():
    report = generate_defect_report(
        invoice_number="INV-TEST",
        decision="APPROVE",
        action_result={},
        trace=None,
    )

    assert report["status"] == "PASSED"
    assert report["defects"] == []


def test_report_handles_invalid_action_result():
    report = generate_defect_report(
        invoice_number="INV-TEST",
        decision="APPROVE",
        action_result="INVALID",
        trace=[],
    )

    assert report["action"] is None
    assert report["status"] == "PASSED"


def test_report_handles_invalid_hallucination_fields():
    report = generate_defect_report(
        invoice_number="INV-TEST",
        decision="APPROVE",
        action_result={},
        trace=[],
        hallucination_result={
            "unsupported_fields": "INVALID"
        },
    )

    assert report["status"] == "PASSED"
    assert report["defects"] == []


def test_report_ignores_non_dictionary_hallucination_items():
    report = generate_defect_report(
        invoice_number="INV-TEST",
        decision="APPROVE",
        action_result={},
        trace=[],
        hallucination_result={
            "unsupported_fields": [
                "INVALID",
                None,
            ]
        },
    )

    assert report["status"] == "PASSED"
    assert report["defects"] == []
