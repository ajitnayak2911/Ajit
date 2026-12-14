
import re
from pathlib import Path

from pypdf import PdfReader
from langchain_core.documents import Document


DOCUMENT_CONTEXT_MAX_CHARS = 1500



BLACK_SQUARE = "\u25A0"
RUPEE = "\u20B9"

CURRENCY_DECLARATION = re.compile(
    r"^[ \t]*Currency[ \t]*:[ \t]*([^\r\n]+)",
    re.IGNORECASE | re.MULTILINE,
)

INR_DECLARATION = re.compile(
    r"(?:Indian\s+rupees?\s*\(INR\)|INR|Indian\s+rupees?)",
    re.IGNORECASE,
)

AMOUNT_PATTERN = re.compile(
    r"\u25A0(?=[ \t]*"
    r"\d+(?:,\d+)*(?:\.\d+)?"
    r"[ \t]+(?:crores?|lakhs?)\b)",
    re.IGNORECASE,
)

FINANCIAL_CONTEXT_PATTERN = re.compile(
    r"(\b(?:average\s+order\s+value|"
    r"total\s+revenue|net\s+revenue|"
    r"purchase\s+price|unit\s+price|"
    r"total\s+cost|total\s+amount)"
    r"\s*(?:was|is|:|=)\s*)"
    r"\u25A0"
    r"(?=[ \t]*\d+(?:,\d+)*(?:\.\d+)?"
    r"(?![\d,.]\d|[\d,])"
    r"(?![ \t]*(?:%|orders?\b|units?\b|items?\b|months?\b)))",
    re.IGNORECASE,
)


def normalize_currency(
    pages: list[tuple[int, str]],
) -> list[tuple[int, str]]:
    """
    Normalize malformed INR currency symbols in
    recognized monetary contexts.

    Preserve unrelated characters and numeric values.
    """

    full_text = "\n".join(
        text for _, text in pages
    )

    declarations = CURRENCY_DECLARATION.findall(
        full_text
    )

    if not declarations:
        return list(pages)

    if not all(
        INR_DECLARATION.fullmatch(value.strip())
        for value in declarations
    ):
        return list(pages)

    normalized = []

    for page_number, text in pages:

        text = AMOUNT_PATTERN.sub(RUPEE, text)

        text = FINANCIAL_CONTEXT_PATTERN.sub(
            lambda match: match.group(1) + RUPEE,
            text,
        )

        normalized.append((page_number, text))

    return normalized


def extract_document_context(pages: list[tuple[int, str]]) -> str:
    """
    Extract introductory document context from the
    first nonempty page.

    Preserve original text without generating or
    inventing document information.
    """

    if not pages:
        return ""

    _, first_page_text = pages[0]

    normalized_text = " ".join(first_page_text.split())

    return normalized_text[:DOCUMENT_CONTEXT_MAX_CHARS]


def load_pdf(pdf_path: str | Path) -> list[Document]:
    """
    Extract PDF text page-by-page and retain source,
    page and document-level context metadata.
    """

    path = Path(pdf_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(
            f"Only PDF files are supported: {path.name}"
        )

    reader = PdfReader(str(path))

    extracted_pages = []

    # Extract all nonempty pages.
    for page_number, page in enumerate(
        reader.pages,
        start=1,
    ):
        text = page.extract_text() or ""

        if text.strip():
            extracted_pages.append(
                (page_number, text)
            )

    if not extracted_pages:
        raise ValueError(
            f"No extractable text found in {path.name}. "
            "It may be a scanned PDF; OCR is not included."
        )

    # Normalize supported currency symbols.
    extracted_pages = normalize_currency(
        extracted_pages
    )

    # Extract shared introductory context.
    document_context = extract_document_context(
        extracted_pages
    )

    context_page = extracted_pages[0][0]

    documents = []

    # Attach document-level context to every page.
    for page_number, text in extracted_pages:

        documents.append(
            Document(
                page_content=text,
                metadata={
                    "source": str(path.resolve()),
                    "file_name": path.name,
                    "page": page_number,
                    "document_context": document_context,
                    "document_context_page": context_page,
                },
            )
        )

    return documents
