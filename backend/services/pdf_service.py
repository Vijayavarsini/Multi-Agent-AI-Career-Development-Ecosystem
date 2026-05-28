"""
PDF extraction service
Uses PyMuPDF binary wheel (no compilation needed on Windows).
Falls back to pypdf, then pdfplumber.
"""
import logging

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract all text from a PDF file. Tries multiple libraries in order."""

    # --- Attempt 1: PyMuPDF (fastest, best quality) --------------------------
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        pages = [page.get_text() for page in doc]
        doc.close()
        text = "\n".join(pages).strip()
        if text:
            logger.info(f"PyMuPDF extracted {len(text)} chars from {file_path}")
            return text
    except Exception as e:
        logger.warning(f"PyMuPDF failed ({e}), trying pypdf...")

    # --- Attempt 2: pypdf (pure Python, no build tools) ----------------------
    try:
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                pages.append(t)
        text = "\n".join(pages).strip()
        if text:
            logger.info(f"pypdf extracted {len(text)} chars from {file_path}")
            return text
    except Exception as e:
        logger.warning(f"pypdf failed ({e}), trying pdfplumber...")

    # --- Attempt 3: pdfplumber ------------------------------------------------
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            pages = [p.extract_text() or "" for p in pdf.pages]
        text = "\n".join(pages).strip()
        if text:
            logger.info(f"pdfplumber extracted {len(text)} chars from {file_path}")
            return text
    except Exception as e:
        logger.error(f"All PDF extractors failed. Last error: {e}")

    return ""
