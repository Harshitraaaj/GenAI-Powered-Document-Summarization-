# import json
# import logging
# from pydantic import ValidationError
# from app.services.ingestion import load_document
# from app.services.chunking import chunk_document
# from app.services.summarizer import run_hierarchical_summarization
# from app.models.schema import SummarizationOutput

# logger = logging.getLogger(__name__)


# def run_pipeline(file_path: str) -> dict:
#     """
#     Executes full document summarization pipeline:

#     1. Document ingestion
#     2. Intelligent chunking
#     3. Hierarchical summarization
#     4. Schema validation (Responsible AI layer)
#     """

#     #Ingestion
#     text = load_document(file_path)

#     if not text or not text.strip():
#         raise RuntimeError("Document contains no extractable text.")

#     logger.info("Document ingestion completed.")

#     #Chunking
#     chunks = chunk_document(text)

#     if not chunks:
#         raise RuntimeError("Chunking failed. No chunks were generated.")

#     logger.info(f"Chunking completed. Total chunks: {len(chunks)}")

#     # Hierarchial Summarization 
#     raw_result = run_hierarchical_summarization(chunks)

#     logger.info("Hierarchical summarization completed.")

#     #Schema Validation
#     try:
#         validated_output = SummarizationOutput(**raw_result)
#     except ValidationError as e:
#         logger.error("Schema validation failed.")
#         raise RuntimeError(f"Schema validation failed: {e}")

#     logger.info("Schema validation successful.")

#     return validated_output.model_dump()


# #Cli Support ( Optional )
# if __name__ == "__main__":
#     result = run_pipeline("./source/sample.pdf")

#     with open("full_summary_output.json", "w", encoding="utf-8") as f:
#         json.dump(result, f, indent=4, ensure_ascii=False)

#     print("Full hierarchical summarization pipeline completed successfully.")

import json
import logging
import time
from pydantic import ValidationError
from app.services.ingestion import load_document
from app.services.chunking import chunk_document
from app.services.summarizer import run_hierarchical_summarization
from app.models.schema import SummarizationOutput

logger = logging.getLogger(__name__)


def run_pipeline(file_path: str) -> dict:
    """
    Executes full document summarization pipeline:

    1. Document ingestion
    2. Intelligent chunking
    3. Hierarchical summarization
    4. Schema validation (Responsible AI layer)
    """

    logger.info(f"Pipeline started for file: {file_path}")

    pipeline_start = time.time()

    try:
        #Ingestion
        ingestion_start = time.time()

        text = load_document(file_path)

        if not text or not text.strip():
            logger.error("Document contains no extractable text.")
            raise RuntimeError("Document contains no extractable text.")

        logger.info(
            f"Document ingestion completed | "
            f"Characters extracted: {len(text)} | "
            f"Time: {round(time.time() - ingestion_start, 2)}s"
        )

        #Chunking
        chunking_start = time.time()

        chunks = chunk_document(text)

        if not chunks:
            logger.error("Chunking failed. No chunks were generated.")
            raise RuntimeError("Chunking failed. No chunks were generated.")

        logger.info(
            f"Chunking completed | "
            f"Total chunks: {len(chunks)} | "
            f"Time: {round(time.time() - chunking_start, 2)}s"
        )

        # Hierarchial Summarization
        summarization_start = time.time()

        raw_result = run_hierarchical_summarization(chunks)

        logger.info(
            f"Hierarchical summarization completed | "
            f"Time: {round(time.time() - summarization_start, 2)}s"
        )

        #Schema Validation
        validation_start = time.time()

        try:
            validated_output = SummarizationOutput(**raw_result)

        except ValidationError as e:
            logger.exception("Schema validation failed.")
            raise RuntimeError(f"Schema validation failed: {e}")

        logger.info(
            f"Schema validation successful | "
            f"Time: {round(time.time() - validation_start, 2)}s"
        )

        total_time = round(time.time() - pipeline_start, 2)

        logger.info(
            f"Pipeline completed successfully | "
            f"Total execution time: {total_time}s"
        )

        return validated_output.model_dump()

    except Exception:
        logger.exception("Pipeline execution failed")
        raise


#Cli Support ( Optional )
if __name__ == "__main__":
    result = run_pipeline("./source/sample.pdf")

    with open("full_summary_output.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=4, ensure_ascii=False)

    print("Full hierarchical summarization pipeline completed successfully.")