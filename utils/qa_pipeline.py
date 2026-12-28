
from utils.trace_validator import validate_trace
from utils.defect_reporter import generate_defect_report
from utils.hallucination_detector import detect_hallucinations


def evaluate_invoice_result(agent_result, invoice_number):
    """
    Validate an invoice agent result and generate a QA report.
    """

    # Validate the main agent result.
    if not isinstance(agent_result, dict):
        agent_result = {}

    # Safely retrieve and validate individual fields.
    trace = agent_result.get("trace", [])
    if not isinstance(trace, list):
        trace = []

    decision = agent_result.get("decision", "UNKNOWN")
    if not isinstance(decision, str):
        decision = "UNKNOWN"

    action_result = agent_result.get("action_result")
    if not isinstance(action_result, dict):
        action_result = {}

    original_text = agent_result.get("original_invoice_text")
    invoice = agent_result.get("invoice")

    # 1. Validate the execution trace.
    validation = validate_trace(trace)

    # 2. Check extracted values against original invoice text.
    hallucination_result = None
    hallucination_status = "SKIPPED"
    hallucination_error = None

    if (
        isinstance(original_text, str)
        and original_text.strip()
        and isinstance(invoice, dict)
    ):
        try:
            detector_response = detect_hallucinations(
                original_text,
                invoice,
            )

            # Validate the detector response.
            if (
                not isinstance(detector_response, dict)
                or not isinstance(
                    detector_response.get("has_hallucinations"),
                    bool,
                )
            ):
                raise ValueError(
                    "Invalid hallucination detector response."
                )

            hallucination_result = detector_response

            hallucination_status = (
                "FAILED"
                if hallucination_result["has_hallucinations"]
                else "PASSED"
            )

        except Exception as exc:
            hallucination_status = "FAILED"
            hallucination_error = str(exc)

    # 3. Generate the final defect report.
    report = generate_defect_report(
        invoice_number=invoice_number,
        decision=decision,
        action_result=action_result,
        trace=trace,
        hallucination_result=hallucination_result,
    )

    # 4. Attach trace validation and hallucination results.
    report["trace_validation"] = validation

    report["hallucination_detection"] = {
        "status": hallucination_status,
        "result": hallucination_result,
        "error": hallucination_error,
    }

    # 5. Invalid execution traces or failed hallucination
    # detection must fail the overall QA report.
    if (
        not validation["valid"]
        or hallucination_status == "FAILED"
    ):
        report["status"] = "FAILED"

    return report
