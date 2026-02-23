from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.concurrency import run_in_threadpool
import os
import uuid
import logging

from app.services.pipeline import run_pipeline
from app.models.schema import SummarizationOutput


app = FastAPI(title="GenAI Document Summarization API")

MAX_FILE_SIZE_MB = 10

# Use centralized logger
logger = logging.getLogger(__name__)


@app.get("/", tags=["Health"])
async def health() -> dict:
    """
    Health check endpoint to verify API status.
    """
    logger.info("Health check endpoint accessed")
    return {"status": "ok"}


# Summarization endpoint
@app.post("/summarize", response_model=SummarizationOutput, tags=["Summarization"])
async def summarize_document(file: UploadFile = File(...)) -> SummarizationOutput:
    """
    Accepts a PDF or TXT document and returns
    hierarchical structured summaries.
    """

    logger.info(f"Received summarization request: {file.filename}")

    # Validate file type
    if not file.filename.lower().endswith((".pdf", ".txt")):
        logger.warning(f"Invalid file type uploaded: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail="Only PDF and TXT files are supported."
        )

    # Read file contents
    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)

    logger.info(f"Uploaded file size: {file_size_mb:.2f} MB")

    # Validate file size
    if file_size_mb > MAX_FILE_SIZE_MB:
        logger.warning(
            f"File too large: {file.filename} ({file_size_mb:.2f} MB)"
        )
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size allowed is {MAX_FILE_SIZE_MB}MB."
        )

    # Create temporary file
    temp_filename = f"temp_{uuid.uuid4().hex}_{file.filename}"
    temp_path = os.path.join(".", temp_filename)

    try:
        # Save uploaded file
        with open(temp_path, "wb") as buffer:
            buffer.write(contents)

        logger.info(f"Temporary file created at {temp_path}")

        # Run pipeline
        logger.info("Starting summarization pipeline")

        result = await run_in_threadpool(run_pipeline, temp_path)

        logger.info(
            f"Summarization completed successfully for {file.filename}"
        )

        return result

    except Exception:
        logger.exception(
            f"Pipeline execution failed for file: {file.filename}"
        )
        raise HTTPException(
            status_code=500,
            detail="Pipeline execution failed."
        )

    finally:
        # Cleanup temporary file
        if os.path.exists(temp_path):
            os.remove(temp_path)
            logger.info(f"Temporary file deleted: {temp_path}")