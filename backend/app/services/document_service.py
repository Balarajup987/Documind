
from pypdf import PdfReader
from pathlib import Path


def extract_text(file_path: str) -> str:
    """
    Extract all text from a PDF.
    Keeps the existing function compatible with current code.
    """

    reader = PdfReader(file_path)

    extracted_text = ""

    for page in reader.pages:
        text = page.extract_text()

        if text:
            extracted_text += text + "\n"

    return extracted_text


def extract_pages(file_path: str) -> list[dict]:
    """
    Extract text from each PDF page separately.
    Page numbers start from 1, as shown in normal PDF viewers.
    """

    reader = PdfReader(file_path)

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()

        if text and text.strip():
            extracted_pages.append({
                "page_number": page_number,
                "text": text.strip()
            })

    return extracted_pages
