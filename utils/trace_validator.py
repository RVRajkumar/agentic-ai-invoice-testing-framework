
EXPECTED_STAGES = ["EXTRACT", "MATCH", "DECIDE", "ACT"]

VALID_DECISIONS = ("APPROVE", "HOLD", "ESCALATE")

EXPECTED_ACTIONS = {
    "APPROVE": "CREATE_PAYMENT",
    "HOLD": "CREATE_REVIEW_TASK",
    "ESCALATE": "ESCALATE",
}


def validate_trace(trace):
    """
    Independently validate the structure and consistency
    of an invoice agent's execution trace.
    """

    errors = []

    if not isinstance(trace, list):
        return {
            "valid": False,
            "errors": ["Trace must be a list."]
        }

    if not trace:
        return {
            "valid": False,
            "errors": ["Trace cannot be empty."]
        }

    # Validate event structures.
    for index, event in enumerate(trace):
        if not isinstance(event, dict):
            errors.append(
                f"Event at index {index} must be a dictionary."
            )

    if errors:
        return {
            "valid": False,
            "errors": errors
        }

    # Validate stage names and sequence.
    stages = [event.get("stage") for event in trace]

    invalid_stages = [
        stage for stage in stages
        if stage not in EXPECTED_STAGES
    ]

    if invalid_stages:
        errors.append(
            f"Invalid stage names found: {invalid_stages}."
        )

    expected_prefix = EXPECTED_STAGES[:len(stages)]

    if stages != expected_prefix:
        errors.append(
            f"Invalid stage sequence: expected {EXPECTED_STAGES}, "
            f"got {stages}."
        )

    if errors:
        return {
            "valid": False,
            "errors": errors
        }

    # Validate statuses.
    for event in trace:
        if event.get("status") not in ("SUCCESS", "FAILED"):
            errors.append(
                f"{event.get('stage')} has an invalid or missing status."
            )

    # Identify explicitly failed stages.
    failed_indices = [
        index
        for index, event in enumerate(trace)
        if event.get("status") == "FAILED"
    ]

    if len(failed_indices) > 1:
        errors.append(
            "Trace cannot contain multiple failed stages."
        )

    # Validate incomplete execution traces.
    if len(trace) < len(EXPECTED_STAGES):

        if not failed_indices:
            errors.append(
                "Incomplete trace must end with a failed stage."
            )

        elif failed_indices[0] != len(trace) - 1:
            errors.append(
                "A failed stage cannot be followed by another stage."
            )

        return {
            "valid": len(errors) == 0,
            "errors": errors
        }

    # Full execution trace.
    # EXTRACT must succeed before later stages.
    if trace[0].get("status") != "SUCCESS":
        errors.append(
            "EXTRACT must succeed before later stages can execute."
        )

    # DECIDE must succeed before ACT.
    if trace[2].get("status") != "SUCCESS":
        errors.append(
            "DECIDE must have SUCCESS status before ACT can execute."
        )

    # MATCH failure may represent a legitimate business mismatch.
    # It is allowed to continue to DECIDE and ACT.

    # Validate decision.
    decision = trace[2].get("decision")

    if decision not in VALID_DECISIONS:
        errors.append(
            "DECIDE has an invalid or missing decision."
        )

    # Validate action consistency.
    action = trace[3].get("action")
    action_status = trace[3].get("status")

    expected_action = EXPECTED_ACTIONS.get(decision)

    if action_status == "SUCCESS" and action != expected_action:
        errors.append(
            f"Action {action} is inconsistent with decision {decision}."
        )

    if action == "CREATE_PAYMENT" and decision != "APPROVE":
        errors.append(
            "CREATE_PAYMENT requires an APPROVE decision."
        )

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }
