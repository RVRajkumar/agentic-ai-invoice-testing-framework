
from agent.invoice_extractor import extract_invoice
from agent.matching_engine import match_invoice
from agent.decision_engine import decide_invoice
from agent.action_executor import ActionExecutor
from api.mock_payment_api import MockPaymentAPI
from utils.pdf_extractor import extract_text_from_pdf


VALID_DECISIONS = {"APPROVE", "HOLD", "ESCALATE"}


def process_invoice(
    raw_invoice,
    purchase_order,
    goods_receipt,
    action_executor=None,
    confidence=None,
):
    """Extract, match, decide, execute and trace an invoice."""

    trace = []
    original_invoice_text = None

    # Stage 1: Extract
    try:
        if (
            isinstance(raw_invoice, str)
            and raw_invoice.lower().endswith(".pdf")
        ):
            original_invoice_text = extract_text_from_pdf(raw_invoice)
            invoice = extract_invoice(original_invoice_text)

        else:
            if isinstance(raw_invoice, str):
                original_invoice_text = raw_invoice

            invoice = extract_invoice(raw_invoice)

        trace.append({
            "stage": "EXTRACT",
            "status": "SUCCESS",
        })

    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        trace.append({
            "stage": "EXTRACT",
            "status": "FAILED",
            "reason": str(exc),
        })

        return {
            "decision": "ESCALATE",
            "reason": "INVOICE_EXTRACTION_FAILED",
            "invoice": None,
            "original_invoice_text": original_invoice_text,
            "action_result": None,
            "trace": trace,
        }

    # Stage 2: Match
    try:
        match_result = match_invoice(
            invoice,
            purchase_order,
            goods_receipt,
        )

        if (
            not isinstance(match_result, dict)
            or not isinstance(match_result.get("matched"), bool)
            or not isinstance(match_result.get("reason"), str)
            or not match_result.get("reason").strip()
        ):
            raise ValueError("Invalid matching engine response.")

    except Exception as exc:
        trace.append({
            "stage": "MATCH",
            "status": "FAILED",
            "reason": str(exc),
        })

        return {
            "decision": "ESCALATE",
            "reason": "MATCHING_FAILED",
            "invoice": invoice,
            "original_invoice_text": original_invoice_text,
            "action_result": None,
            "trace": trace,
        }

    trace.append({
        "stage": "MATCH",
        "status": (
            "SUCCESS" if match_result["matched"] else "FAILED"
        ),
        "reason": match_result["reason"],
    })

    # Stage 3: Decide
    if confidence is None:
        if isinstance(raw_invoice, dict):
            confidence = raw_invoice.get("confidence", 0.0)
        else:
            confidence = 0.0

    decision_input = {
        "amount": invoice["amount"],
        "po_exists": purchase_order is not None,
        "three_way_match": match_result["matched"],
        "confidence": confidence,
    }

    try:
        decision = decide_invoice(decision_input)

        if (
            not isinstance(decision, str)
            or decision not in VALID_DECISIONS
        ):
            raise ValueError("Invalid decision engine response.")

    except Exception as exc:
        trace.append({
            "stage": "DECIDE",
            "status": "FAILED",
            "reason": str(exc),
        })

        return {
            "decision": "ESCALATE",
            "reason": "DECISION_FAILED",
            "invoice": invoice,
            "original_invoice_text": original_invoice_text,
            "action_result": None,
            "trace": trace,
        }

    trace.append({
        "stage": "DECIDE",
        "status": "SUCCESS",
        "decision": decision,
    })

    # Stage 4: Execute the selected action
    if action_executor is None:
        action_executor = ActionExecutor(MockPaymentAPI())

    try:
        action_result = action_executor.execute(invoice, decision)

        if (
            not isinstance(action_result, dict)
            or not isinstance(action_result.get("success"), bool)
            or not isinstance(action_result.get("action"), str)
            or not action_result.get("action")
        ):
            raise ValueError("Invalid action executor response.")

        trace.append({
            "stage": "ACT",
            "status": (
                "SUCCESS" if action_result["success"] else "FAILED"
            ),
            "action": action_result["action"],
            "reason": action_result.get("reason"),
        })

    except Exception as exc:
        action_result = {
            "success": False,
            "action": "EXECUTION_FAILED",
            "reason": str(exc),
        }

        trace.append({
            "stage": "ACT",
            "status": "FAILED",
            "action": "EXECUTION_FAILED",
            "reason": str(exc),
        })

    return {
        "decision": decision,
        "reason": match_result["reason"],
        "invoice": invoice,
        "action_result": action_result,
        "original_invoice_text": original_invoice_text,
        "trace": trace,
    }
