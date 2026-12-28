
from pathlib import Path

import pymupdf


def extract_text_from_pdf(pdf_path):
    """
    Extract text from a digital PDF invoice.

    Args:
        pdf_path: Path to the PDF invoice.

    Returns:
        Extracted text from all PDF pages as a string.

    Raises:
        ValueError: If the path is invalid, the PDF is unreadable,
                    password-protected, or contains no extractable text.
        FileNotFoundError: If the PDF file does not exist.
    """

    # Step 1: Validate the input path
    try:
        path = Path(pdf_path)
    except (TypeError, ValueError) as error:
        raise ValueError("Invalid PDF file path.") from error

    if not path.is_file():
        raise FileNotFoundError(
            f"PDF file not found: {pdf_path}"
        )

    # Step 2: Open the PDF and extract text
    try:
        with pymupdf.open(str(path)) as document:

            # Check whether the PDF requires a password
            if document.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            extracted_pages = []

            # Extract text from every page
            for page in document:
                page_text = page.get_text("text")
                extracted_pages.append(page_text)

            # Combine extracted text
            extracted_text = "\n".join(extracted_pages)

    except ValueError:
        raise

    except (pymupdf.FileDataError, RuntimeError, OSError) as error:
        raise ValueError(
            f"Unable to read PDF file: {error}"
        ) from error

    # Step 3: Validate extracted content
    if not extracted_text.strip():
        raise ValueError(
            "No extractable text found in PDF. "
            "The PDF may be scanned or image-based."
        )

    return extracted_text
