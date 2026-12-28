import json
import urllib.request


def call_ollama(invoice_text):
    url = "http://localhost:11434/api/generate"

    payload = {
        "model": "qwen2.5:1.5b",
        "prompt": f"""
        Extract the following fields from this invoice:
        supplier, invoice_number, amount, tax, po_number.

        Return only valid JSON.

        Invoice:
        {invoice_text}
        """,
        "stream": False,
        "format": "json"
    }

    request_data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=request_data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))

    return json.loads(result["response"])


if __name__ == "__main__":
    invoice_text = """
    ABC Technologies issued invoice INV-1001
    for amount 850, tax 85,
    referencing purchase order PO-101.
    """

    extracted_data = call_ollama(invoice_text)

    print("Extracted Invoice Data:")
    print(json.dumps(extracted_data, indent=4))
