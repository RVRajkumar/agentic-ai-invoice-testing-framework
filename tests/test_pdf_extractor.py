
import pymupdf
import pytest

from utils.pdf_extractor import extract_text_from_pdf


def create_sample_pdf(pdf_path):
    """Create a sample digital invoice PDF."""

    document = pymupdf.open()
    page = document.new_page()

    page.insert_text(
        (72, 72),
        "Supplier: ABC Technologies\n"
        "Invoice Number: INV-2001\n"
        "Amount: 850\n"
        "Tax: 85\n"
        "PO Number: PO-101"
    )

    document.save(str(pdf_path))
    document.close()


def test_extract_text_from_valid_pdf(tmp_path):
    pdf_path = tmp_path / "sample_invoice.pdf"

    create_sample_pdf(pdf_path)

    result = extract_text_from_pdf(pdf_path)

    assert "ABC Technologies" in result
    assert "INV-2001" in result
    assert "Amount: 850" in result
    assert "PO-101" in result


def test_extract_text_from_missing_pdf():
    with pytest.raises(FileNotFoundError):
        extract_text_from_pdf("missing_invoice.pdf")


def test_extract_text_from_empty_pdf(tmp_path):
    pdf_path = tmp_path / "empty_invoice.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(str(pdf_path))
    document.close()

    with pytest.raises(ValueError, match="No extractable text"):
        extract_text_from_pdf(pdf_path)


def test_extract_text_from_invalid_pdf(tmp_path):
    pdf_path = tmp_path / "invalid_invoice.pdf"
    pdf_path.write_text("This is not a valid PDF file.")

    with pytest.raises(ValueError, match="Unable to read PDF"):
        extract_text_from_pdf(pdf_path)


def test_extract_text_from_multi_page_pdf(tmp_path):
    pdf_path = tmp_path / "multi_page_invoice.pdf"

    document = pymupdf.open()

    first_page = document.new_page()
    first_page.insert_text((72, 72), "Invoice Number: INV-3001")

    second_page = document.new_page()
    second_page.insert_text((72, 72), "Supplier: XYZ Technologies")

    document.save(str(pdf_path))
    document.close()

    result = extract_text_from_pdf(pdf_path)

    assert "INV-3001" in result
    assert "XYZ Technologies" in result


def test_extract_text_from_password_protected_pdf(tmp_path):
    pdf_path = tmp_path / "protected_invoice.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Protected invoice")

    document.save(
        str(pdf_path),
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner-password",
        user_pw="user-password",
    )
    document.close()

    with pytest.raises(
        ValueError,
        match="Password-protected PDFs are not supported",
    ):
        extract_text_from_pdf(pdf_path)


def test_extract_text_from_whitespace_only_pdf(tmp_path):
    pdf_path = tmp_path / "whitespace_invoice.pdf"

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "   \n   ")
    document.save(str(pdf_path))
    document.close()

    with pytest.raises(ValueError, match="No extractable text"):
        extract_text_from_pdf(pdf_path)


def test_extract_text_from_directory(tmp_path):
    directory = tmp_path / "not_a_pdf"
    directory.mkdir()

    with pytest.raises(FileNotFoundError):
        extract_text_from_pdf(directory)
