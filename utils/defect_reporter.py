
def generate_defect_report(
    invoice_number,
    decision,
    action_result,
    trace,
    hallucination_result=None,
):
    """Generate a QA report from an invoice agent's execution trace."""

    defects = []

    # 1. Normalize and validate input data.
    if not isinstance(trace, list):
        trace = []

    if not isinstance(action_result, dict):
        action_result = {}

    if not isinstance(decision, str):
        decision = "UNKNOWN"

    # 2. Identify failures in the agent execution trace.
    for event in trace:
        if not isinstance(event, dict):
            continue

        stage = event.get("stage", "UNKNOWN")
        status = event.get("status")
        reason = event.get("reason", "UNKNOWN_FAILURE")

        if status != "FAILED":
            continue

        # Expected business exceptions are not software defects.
        if stage == "MATCH":
            if (
                reason in ("PO_AMOUNT_MISMATCH", "INVOICE_AMOUNT_MISMATCH")
                and decision == "HOLD"
            ):
                continue

            if (
                reason == "PURCHASE_ORDER_NOT_FOUND"
                and decision == "ESCALATE"
            ):
                continue

        if reason == "DUPLICATE_PAYMENT":
            recommendation = (
                "Verify payment idempotency and duplicate handling."
            )
        elif stage == "EXTRACT":
            recommendation = (
                "Check required invoice fields and extraction validation."
            )
        elif stage == "MATCH":
            recommendation = (
                "Investigate matching logic and verify source records."
            )
        elif stage == "ACT":
            recommendation = (
                "Investigate action execution and downstream API response."
            )
        else:
            recommendation = (
                "Review the failed stage and its recorded evidence."
            )

        defects.append({
            "stage": stage,
            "reason": reason,
            "recommendation": recommendation,
        })

    # 3. Report unsupported values found by hallucination detection.
    if isinstance(hallucination_result, dict):
        unsupported_fields = hallucination_result.get(
            "unsupported_fields", []
        )

        if isinstance(unsupported_fields, list):
            for item in unsupported_fields:
                if not isinstance(item, dict):
                    continue

                defects.append({
                    "stage": "AI_QUALITY",
                    "reason": "UNSUPPORTED_EXTRACTED_VALUE",
                    "field": item.get("field", "UNKNOWN"),
                    "value": item.get("value"),
                    "recommendation": (
                        "Verify this extracted value against the original "
                        "invoice. Review the extraction prompt or model output."
                    ),
                })

    # 4. Generate the final report.
    return {
        "invoice_number": invoice_number,
        "decision": decision,
        "status": "FAILED" if defects else "PASSED",
        "action": action_result.get("action"),
        "defects": defects,
    }
