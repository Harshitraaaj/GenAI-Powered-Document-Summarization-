# from typing import List, Dict
# from langchain_text_splitters import RecursiveCharacterTextSplitter


# ENCODING_NAME = "cl100k_base"

# def chunk_document(
#     text: str,
#     chunk_size: int = 1400,
#     chunk_overlap: int = 100
# ) -> List[Dict]:

#     if not text or not text.strip():
#         return []

#     splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
#         encoding_name=ENCODING_NAME,
#         chunk_size=chunk_size,
#         chunk_overlap=chunk_overlap,
#         separators=["\n\n", "\n", ". ", " ", ""]
#     )

#     raw_chunks = splitter.split_text(text)

#     return [
#         {
#             "chunk_id": idx + 1,
#             "content": chunk.strip(),
#             "char_length": len(chunk.strip()),
#         }
#         for idx, chunk in enumerate(raw_chunks)
#         if chunk.strip()
#     ]

from typing import List, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
import logging

logger = logging.getLogger(__name__)

ENCODING_NAME = "cl100k_base"


def chunk_document(
    text: str,
    chunk_size: int = 1400,
    chunk_overlap: int = 100
) -> List[Dict]:

    logger.info("Starting document chunking")

    if not text or not text.strip():
        logger.warning("Empty document received for chunking")
        return []

    logger.info(
        f"Chunk configuration | "
        f"chunk_size={chunk_size}, overlap={chunk_overlap}"
    )

    try:
        splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
            encoding_name=ENCODING_NAME,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""]
        )

        raw_chunks = splitter.split_text(text)

        chunks = [
            {
                "chunk_id": idx + 1,
                "content": chunk.strip(),
                "char_length": len(chunk.strip()),
            }
            for idx, chunk in enumerate(raw_chunks)
            if chunk.strip()
        ]

        logger.info(f"Chunking completed successfully | Total chunks: {len(chunks)}")

        return chunks

    except Exception:
        logger.exception("Chunking failed")
        raise