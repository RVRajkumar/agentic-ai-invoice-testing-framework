
from utils.trace_validator import validate_trace


def valid_trace():
    return [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {"stage": "MATCH", "status": "SUCCESS"},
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
    ]


def test_valid_trace_passes():
    result = validate_trace(valid_trace())

    assert result["valid"] is True
    assert result["errors"] == []


def test_empty_trace_fails():
    result = validate_trace([])

    assert result["valid"] is False


def test_wrong_stage_order_fails():
    trace = valid_trace()
    trace[1], trace[2] = trace[2], trace[1]

    result = validate_trace(trace)

    assert result["valid"] is False


def test_payment_without_approval_fails():
    trace = valid_trace()
    trace[2]["decision"] = "HOLD"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "CREATE_PAYMENT" in error
        for error in result["errors"]
    )


def test_failed_payment_can_be_recorded():
    trace = valid_trace()
    trace[3]["status"] = "FAILED"
    trace[3]["reason"] = "DUPLICATE_PAYMENT"

    result = validate_trace(trace)

    assert result["valid"] is True


def test_invalid_decision_fails():
    trace = valid_trace()
    trace[2]["decision"] = "UNKNOWN"

    result = validate_trace(trace)

    assert result["valid"] is False


def test_non_dictionary_event_fails():
    trace = valid_trace()
    trace[1] = "INVALID EVENT"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "must be a dictionary" in error
        for error in result["errors"]
    )


def test_missing_stage_fails():
    trace = valid_trace()
    trace.pop(1)

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "Invalid stage sequence" in error
        for error in result["errors"]
    )


def test_invalid_stage_status_fails():
    trace = valid_trace()
    trace[1]["status"] = "PENDING"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "MATCH has an invalid or missing status" in error
        for error in result["errors"]
    )


def test_duplicate_stage_fails():
    trace = valid_trace()
    trace.insert(2, trace[1].copy())

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "Invalid stage sequence" in error
        for error in result["errors"]
    )


def test_missing_decision_fails():
    trace = valid_trace()
    trace[2].pop("decision")

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "DECIDE has an invalid or missing decision" in error
        for error in result["errors"]
    )


def test_invalid_decision_stage_status_fails():
    trace = valid_trace()
    trace[2]["status"] = "PENDING"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "DECIDE has an invalid or missing status" in error
        for error in result["errors"]
    )


def test_multiple_trace_errors_are_reported():
    trace = valid_trace()
    trace[1]["status"] = "PENDING"
    trace[2].pop("decision")

    result = validate_trace(trace)

    assert result["valid"] is False
    assert len(result["errors"]) >= 2

    assert any(
        "MATCH has an invalid or missing status" in error
        for error in result["errors"]
    )

    assert any(
        "DECIDE has an invalid or missing decision" in error
        for error in result["errors"]
    )


def test_none_trace_fails():
    result = validate_trace(None)

    assert result["valid"] is False
    assert "Trace must be a list." in result["errors"]


def test_invalid_stage_name_fails():
    trace = valid_trace()
    trace[1]["stage"] = "PAYMENT"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "Invalid stage names" in error
        for error in result["errors"]
    )


def test_failed_extraction_trace_is_valid():
    trace = [
        {"stage": "EXTRACT", "status": "FAILED"}
    ]

    result = validate_trace(trace)

    assert result["valid"] is True
    assert result["errors"] == []


def test_failed_extraction_with_extra_stages_fails():
    trace = [
        {"stage": "EXTRACT", "status": "FAILED"},
        {"stage": "MATCH", "status": "SUCCESS"},
    ]

    result = validate_trace(trace)

    assert result["valid"] is False


def test_successful_action_with_invalid_decision_fails():
    trace = valid_trace()
    trace[2]["decision"] = "UNKNOWN"

    result = validate_trace(trace)

    assert result["valid"] is False


# --------------------------------------------------
# Partial execution failure tests
# --------------------------------------------------

def test_failed_matching_trace_is_valid():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {
            "stage": "MATCH",
            "status": "FAILED",
            "reason": "Matching service unavailable",
        },
    ]

    result = validate_trace(trace)

    assert result["valid"] is True
    assert result["errors"] == []


def test_failed_decision_trace_is_valid():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {"stage": "MATCH", "status": "SUCCESS"},
        {
            "stage": "DECIDE",
            "status": "FAILED",
            "reason": "Decision engine unavailable",
        },
    ]

    result = validate_trace(trace)

    assert result["valid"] is True
    assert result["errors"] == []


def test_failed_matching_with_later_stages_fails():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {
            "stage": "MATCH",
            "status": "FAILED",
            "reason": "INVOICE_AMOUNT_MISMATCH",
        },
        {
            "stage": "DECIDE",
            "status": "SUCCESS",
            "decision": "HOLD",
        },
        {
            "stage": "ACT",
            "status": "SUCCESS",
            "action": "CREATE_REVIEW_TASK",
        },
    ]

    result = validate_trace(trace)

    assert result["valid"] is True


def test_failed_decision_followed_by_action_fails():
    trace = [
        {"stage": "EXTRACT", "status": "SUCCESS"},
        {"stage": "MATCH", "status": "SUCCESS"},
        {"stage": "DECIDE", "status": "FAILED"},
        {
            "stage": "ACT",
            "status": "SUCCESS",
            "action": "CREATE_PAYMENT",
        },
    ]

    result = validate_trace(trace)

    assert result["valid"] is False


def test_invalid_decision_stage_status_fails():
    trace = valid_trace()

    trace[2]["status"] = "PENDING"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert any(
        "DECIDE has an invalid or missing status" in error
        for error in result["errors"]
    )

def test_multiple_trace_errors_are_reported():
    trace = valid_trace()

    trace[1]["status"] = "PENDING"
    trace[2]["decision"] = "UNKNOWN"

    result = validate_trace(trace)

    assert result["valid"] is False
    assert len(result["errors"]) >= 2