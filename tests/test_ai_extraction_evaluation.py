import os
import pytest
from utils.ai_evaluator import evaluate_extraction, evaluate_dataset
from agent.invoice_extractor import extract_invoice


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_REAL_OLLAMA_TESTS") != "1",
    reason="Real Ollama evaluation tests require explicit opt-in"
)


INVOICE_DATASET = [
    {
        "invoice_text": """
        ABC Technologies
        Invoice Number: INV-1001
        Amount: 850
        Tax: 85
        Purchase Order: PO-101
        """,
        "expected": {
            "supplier": "ABC Technologies",
            "invoice_number": "INV-1001",
            "amount": 850,
            "tax": 85,
            "po_number": "PO-101",
        },
    },
    {
        "invoice_text": """
        Global Office Supplies
        Invoice Number: INV-2002
        Total Amount: 1200
        GST: 216
        PO Reference: PO-202
        """,
        "expected": {
            "supplier": "Global Office Supplies",
            "invoice_number": "INV-2002",
            "amount": 1200,
            "tax": 216,
            "po_number": "PO-202",
        },
    },
    {
        "invoice_text": """
        Tech Solutions Pvt Ltd
        Bill No: INV-3003
        Invoice Value: 950
        Tax Amount: 171
        Order Reference: PO-303
        """,
        "expected": {
            "supplier": "Tech Solutions Pvt Ltd",
            "invoice_number": "INV-3003",
            "amount": 950,
            "tax": 171,
            "po_number": "PO-303",
        },
    },
]



@pytest.mark.parametrize("test_case", INVOICE_DATASET)
def test_real_llm_invoice_extraction_accuracy(test_case):
    extracted = extract_invoice(test_case["invoice_text"])
    expected = test_case["expected"]

    report = evaluate_extraction(expected, extracted)

    print("\nAI Extraction Evaluation Report")
    print(f"Total Fields: {report['total_fields']}")
    print(f"Correct Fields: {report['correct_fields']}")
    print(f"Accuracy: {report['accuracy']}%")

    for field, result in report["field_results"].items():
        print(
            f"{field}: "
            f"Expected={result['expected']}, "
            f"Actual={result['actual']}, "
            f"Correct={result['correct']}"
        )

    assert report["accuracy"] == 100.0


def test_dataset_wide_ai_extraction_accuracy():

    extraction_reports = []

    for test_case in INVOICE_DATASET:
        extracted = extract_invoice(test_case["invoice_text"])
        expected = test_case["expected"]

        report = evaluate_extraction(expected, extracted)
        extraction_reports.append(report)

    dataset_report = evaluate_dataset(extraction_reports)

    print("\nDataset-Wide AI Extraction Evaluation")
    print("=" * 40)

    print(f"Total Invoices: {dataset_report['total_invoices']}")
    print(f"Total Fields: {dataset_report['total_fields']}")
    print(f"Correct Fields: {dataset_report['correct_fields']}")

    print(f"Overall Accuracy: {dataset_report['overall_accuracy']}%")

    print(
        f"Fully Correct Invoices: "
        f"{dataset_report['fully_correct_invoices']}"
    )

    print("\nField-Level Accuracy:")

    for field, stats in dataset_report["field_accuracy"].items():
        print(
            f"{field}: "
            f"{stats['correct']}/{stats['total']} "
            f"({stats['accuracy']}%)"
        )

    assert dataset_report["overall_accuracy"] == 100.0
    assert (
        dataset_report["fully_correct_invoices"]
        == len(INVOICE_DATASET)
    )