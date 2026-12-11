from pathlib import Path
from pypdf import PdfReader
from langchain_core.documents import Document

def load_pdf(pdf_path: str | Path) -> list[Document]:
    """Extract PDF text page-by-page and retain source/page metadata."""
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Only PDF files are supported: {path.name}")

    reader = PdfReader(str(path))
    documents = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            documents.append(
                Document(
                    page_content=text,
                    metadata={
                        "source": str(path.resolve()),
                        "file_name": path.name,
                        "page": page_number,
                    },
                )
            )

    if not documents:
        raise ValueError(
            f"No extractable text found in {path.name}. It may be a scanned PDF; OCR is not included."
        )
    return documents
