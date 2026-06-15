"""
Resume text extraction service.
Handles PDF and DOCX file parsing into plain text.
"""

import os
import fitz  # pymupdf
from docx import Document

from app.utils.logger import logger


class ExtractionError(Exception):
    """Raised when text extraction from a file fails."""
    pass


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text content from a PDF file.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Extracted text as a single string.

    Raises:
        ExtractionError: If the PDF cannot be read or contains no text.
    """
    try:
        logger.info(f"Extracting text from PDF: {file_path}")
        doc = fitz.open(file_path)
        text_parts = []
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text:
                text_parts.append(page_text)
            logger.debug(f"Page {page_num + 1}: extracted {len(page_text)} characters")
        doc.close()

        full_text = "\n".join(text_parts).strip()
        if not full_text:
            raise ExtractionError("PDF file contains no extractable text.")

        logger.info(f"Successfully extracted {len(full_text)} characters from PDF")
        return full_text

    except ExtractionError:
        raise
    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}")
        raise ExtractionError(f"Failed to extract text from PDF: {e}")


def extract_text_from_docx(file_path: str) -> str:
    """
    Extract text content from a DOCX file.

    Args:
        file_path: Path to the DOCX file.

    Returns:
        Extracted text as a single string.

    Raises:
        ExtractionError: If the DOCX cannot be read or contains no text.
    """
    try:
        logger.info(f"Extracting text from DOCX: {file_path}")
        doc = Document(file_path)
        text_parts = [para.text for para in doc.paragraphs if para.text.strip()]

        full_text = "\n".join(text_parts).strip()
        if not full_text:
            raise ExtractionError("DOCX file contains no extractable text.")

        logger.info(f"Successfully extracted {len(full_text)} characters from DOCX")
        return full_text

    except ExtractionError:
        raise
    except Exception as e:
        logger.error(f"Failed to extract text from DOCX: {e}")
        raise ExtractionError(f"Failed to extract text from DOCX: {e}")


def extract_text(file_path: str) -> str:
    """
    Extract text from a file based on its extension.

    Args:
        file_path: Path to the uploaded file (.pdf or .docx).

    Returns:
        Extracted text as a single string.

    Raises:
        ExtractionError: If the file format is unsupported or extraction fails.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    else:
        raise ExtractionError(f"Unsupported file format: '{ext}'. Only .pdf and .docx are accepted.")
