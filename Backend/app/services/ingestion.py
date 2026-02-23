# import os
# import re
# from typing import Optional
# import fitz 

# #Generic cleaning suitable for any document.
# def clean_text(text: str) -> str:
    
#     # Fix words broken across lines (hyphen line breaks)
#     text = re.sub(r"-\s*\n\s*", "", text)

#     # Convert multiple newlines into single space
#     text = re.sub(r"\n+", " ", text)

#     # Remove standalone page numbers like "Page 23"
#     text = re.sub(r"\bPage\s*\d+\b", "", text)

#     # Remove excessive whitespace
#     text = re.sub(r"\s+", " ", text)

#     return text.strip()

#     #Extract text from PDF using PyMuPDF.
# def extract_from_pdf(file_path: str) -> str:
    
#     doc = fitz.open(file_path)
#     extracted_pages = []

#     for page_number, page in enumerate(doc):
#         try:
#             # Extract text in blocks 
#             blocks = page.get_text("blocks")
#             page_text = ""

#             for block in blocks:
#                 block_text = block[4]
#                 if block_text.strip():
#                     page_text += block_text + "\n"

#             cleaned = clean_text(page_text)
#             extracted_pages.append(cleaned)

#         except Exception as e:
#             print(f" Error reading page {page_number + 1}: {e}")

#     doc.close()

#     return "\n\n".join(extracted_pages)


# #Extract text from TXT file.
# def extract_from_txt(file_path: str) -> str:

#     try:
#         with open(file_path, "r", encoding="utf-8") as file:
#             text = file.read()

#         return clean_text(text)

#     except Exception as e:
#         raise RuntimeError(f"Error reading TXT file: {e}")


# #Automatically detect file type and extract text.
# def load_document(file_path: str) -> str:
   
#     if not os.path.exists(file_path):
#         raise FileNotFoundError(f"File not found: {file_path}")

#     extension = os.path.splitext(file_path)[1].lower()

#     if extension == ".pdf":
#         return extract_from_pdf(file_path)

#     elif extension == ".txt":
#         return extract_from_txt(file_path)

#     else:
#         raise ValueError("Unsupported file type. Only PDF and TXT are supported.")
    

# # code for testing the ingestion module independently

# if __name__ == "__main__":
#     file_path = "../source/sample.txt"  

#     print("Loading document...")

#     text = load_document(file_path)

#     print("Extraction Successful")
#     print(f"Total Characters Extracted: {len(text)}")

#     print("\n Preview :\n")
#     print(text)

import os
import re
from typing import Optional
import fitz
import logging

logger = logging.getLogger(__name__)

#Generic cleaning suitable for any document.
def clean_text(text: str) -> str:
    
    # Fix words broken across lines (hyphen line breaks)
    text = re.sub(r"-\s*\n\s*", "", text)

    # Convert multiple newlines into single space
    text = re.sub(r"\n+", " ", text)

    # Remove standalone page numbers like "Page 23"
    text = re.sub(r"\bPage\s*\d+\b", "", text)

    # Remove excessive whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


    #Extract text from PDF using PyMuPDF.
def extract_from_pdf(file_path: str) -> str:
    
    logger.info(f"Starting PDF extraction: {file_path}")

    doc = fitz.open(file_path)
    extracted_pages = []

    for page_number, page in enumerate(doc):
        try:
            # Extract text in blocks 
            blocks = page.get_text("blocks")
            page_text = ""

            for block in blocks:
                block_text = block[4]
                if block_text.strip():
                    page_text += block_text + "\n"

            cleaned = clean_text(page_text)
            extracted_pages.append(cleaned)

        except Exception as e:
            logger.exception(
                f"Error reading page {page_number + 1}"
            )

    doc.close()

    final_text = "\n\n".join(extracted_pages)

    logger.info(
        f"PDF extraction completed | "
        f"Pages extracted: {len(extracted_pages)} | "
        f"Characters: {len(final_text)}"
    )

    return final_text


#Extract text from TXT file.
def extract_from_txt(file_path: str) -> str:

    logger.info(f"Starting TXT extraction: {file_path}")

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            text = file.read()

        cleaned_text = clean_text(text)

        logger.info(
            f"TXT extraction completed | Characters: {len(cleaned_text)}"
        )

        return cleaned_text

    except Exception as e:
        logger.exception("Error reading TXT file")
        raise RuntimeError(f"Error reading TXT file: {e}")


#Automatically detect file type and extract text.
def load_document(file_path: str) -> str:
   
    logger.info(f"Loading document: {file_path}")

    if not os.path.exists(file_path):
        logger.error(f"File not found: {file_path}")
        raise FileNotFoundError(f"File not found: {file_path}")

    extension = os.path.splitext(file_path)[1].lower()

    logger.info(f"Detected file type: {extension}")

    if extension == ".pdf":
        text = extract_from_pdf(file_path)

    elif extension == ".txt":
        text = extract_from_txt(file_path)

    else:
        logger.error("Unsupported file type encountered")
        raise ValueError("Unsupported file type. Only PDF and TXT are supported.")

    if not text.strip():
        logger.warning("Document extraction produced empty text")

    logger.info("Document ingestion completed successfully")

    return text
    

# code for testing the ingestion module independently

if __name__ == "__main__":
    file_path = "../source/sample.txt"  

    print("Loading document...")

    text = load_document(file_path)

    print("Extraction Successful")
    print(f"Total Characters Extracted: {len(text)}")

    print("\n Preview :\n")
    print(text)