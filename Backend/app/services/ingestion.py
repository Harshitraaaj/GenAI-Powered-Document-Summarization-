import os
import re
import fitz
import logging

from app.core.config import (
    SUPPORTED_EXTENSIONS,
    TEXT_FILE_ENCODING,
    PDF_EXTRACTION_MODE,
    ENABLE_TEXT_CLEANING,
    TEST_SAMPLE_PATH,
)

logger = logging.getLogger(__name__)


# Text Cleaning
def clean_text(text: str) -> str:

    if not ENABLE_TEXT_CLEANING:
        return text

    text = re.sub(r"-\s*\n\s*", "", text)
    text = re.sub(r"\n+", " ", text)
    text = re.sub(r"\bPage\s*\d+\b", "", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()

# PDF Extraction
def extract_from_pdf(file_path: str) -> str:

    logger.info(f"Starting PDF extraction: {file_path}")

    doc = fitz.open(file_path)
    extracted_pages = []

    for page_number, page in enumerate(doc):

        try:
            blocks = page.get_text(PDF_EXTRACTION_MODE)

            page_text = ""
            for block in blocks:
                block_text = block[4]

                if block_text.strip():
                    page_text += block_text + "\n"

            extracted_pages.append(clean_text(page_text))

        except Exception:
            logger.exception(
                f"Error reading page {page_number + 1}"
            )

    doc.close()

    final_text = "\n\n".join(extracted_pages)

    logger.info(
        f"PDF extraction completed | "
        f"Pages: {len(extracted_pages)} | "
        f"Characters: {len(final_text)}"
    )

    return final_text

# TXT Extraction
def extract_from_txt(file_path: str) -> str:

    logger.info(f"Starting TXT extraction: {file_path}")

    try:
        with open(
            file_path,
            "r",
            encoding=TEXT_FILE_ENCODING,
        ) as file:

            text = file.read()

        cleaned_text = clean_text(text)

        logger.info(
            f"TXT extraction completed | "
            f"Characters: {len(cleaned_text)}"
        )

        return cleaned_text

    except Exception as e:
        logger.exception("Error reading TXT file")
        raise RuntimeError(f"Error reading TXT file: {e}")

# Document Loader
def load_document(file_path: str) -> str:

    logger.info(f"Loading document: {file_path}")

    if not os.path.exists(file_path):
        raise FileNotFoundError(file_path)

    extension = os.path.splitext(file_path)[1].lower()

    logger.info(f"Detected file type: {extension}")

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {extension}"
        )

    if extension == ".pdf":
        text = extract_from_pdf(file_path)

    elif extension == ".txt":
        text = extract_from_txt(file_path)

    if not text.strip():
        logger.warning("Empty extracted document")

    logger.info("Document ingestion completed")

    return text

# Local Testing
if __name__ == "__main__":

    logger.info("Running ingestion test")

    text = load_document(TEST_SAMPLE_PATH)

    print("Extraction Successful")
    print(f"Characters Extracted: {len(text)}")