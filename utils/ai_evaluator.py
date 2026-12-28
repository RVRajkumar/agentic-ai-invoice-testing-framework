def evaluate_extraction(expected, actual):
    """
    Compare expected invoice fields with actual AI-extracted fields.
    """

    field_results = {}
    correct_fields = 0
    total_fields = len(expected)

    for field, expected_value in expected.items():
        actual_value = actual.get(field)

        is_correct = actual_value == expected_value

        field_results[field] = {
            "expected": expected_value,
            "actual": actual_value,
            "correct": is_correct,
        }

        if is_correct:
            correct_fields += 1

    accuracy = (
        correct_fields / total_fields * 100
        if total_fields > 0
        else 0
    )

    return {
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "accuracy": round(accuracy, 2),
        "field_results": field_results,
    }


def evaluate_dataset(extraction_reports):
    """
    Aggregate extraction evaluation reports across an invoice dataset.
    """

    total_invoices = len(extraction_reports)

    total_fields = 0
    correct_fields = 0

    field_accuracy = {}
    fully_correct_invoices = 0

    for report in extraction_reports:
        total_fields += report["total_fields"]
        correct_fields += report["correct_fields"]

        if report["accuracy"] == 100.0:
            fully_correct_invoices += 1

        for field, result in report["field_results"].items():

            if field not in field_accuracy:
                field_accuracy[field] = {
                    "total": 0,
                    "correct": 0,
                }

            field_accuracy[field]["total"] += 1

            if result["correct"]:
                field_accuracy[field]["correct"] += 1

    overall_accuracy = (
        correct_fields / total_fields * 100
        if total_fields > 0
        else 0
    )

    for field, stats in field_accuracy.items():
        stats["accuracy"] = round(
            stats["correct"] / stats["total"] * 100,
            2,
        )

    return {
        "total_invoices": total_invoices,
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "overall_accuracy": round(overall_accuracy, 2),
        "fully_correct_invoices": fully_correct_invoices,
        "field_accuracy": field_accuracy,
    }