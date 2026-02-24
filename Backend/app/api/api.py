from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.concurrency import run_in_threadpool
import os
import uuid
import logging

from app.services.pipeline import run_pipeline
from app.models.schema import SummarizationOutput
from app.core.config import (
    APP_TITLE,
    MAX_FILE_SIZE_MB,
    ALLOWED_FILE_TYPES,
    TEMP_DIR,
    TEMP_FILE_PREFIX,
)

app = FastAPI(title=APP_TITLE)

logger = logging.getLogger(__name__)


@app.get("/", tags=["Health"])
async def health() -> dict:
    logger.info("Health check endpoint accessed")
    return {"status": "ok"}


@app.post(
    "/summarize",
    response_model=SummarizationOutput,
    tags=["Summarization"],
)
async def summarize_document(
    file: UploadFile = File(...)
) -> SummarizationOutput:

    logger.info(f"Received summarization request: {file.filename}")

    #File type validation
    if not file.filename.lower().endswith(ALLOWED_FILE_TYPES):
        logger.warning(f"Invalid file type uploaded: {file.filename}")
        raise HTTPException(
            status_code=400,
            detail="Only supported file types allowed."
        )

    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)

    logger.info(f"Uploaded file size: {file_size_mb:.2f} MB")

    #File size validation
    if file_size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max size allowed is {MAX_FILE_SIZE_MB}MB."
        )

    # Temp file path from config
    temp_filename = (
        f"{TEMP_FILE_PREFIX}_"
        f"{uuid.uuid4().hex}_{file.filename}"
    )

    temp_path = TEMP_DIR / temp_filename

    try:
        with open(temp_path, "wb") as buffer:
            buffer.write(contents)

        logger.info(f"Temporary file created at {temp_path}")

        result = await run_in_threadpool(
            run_pipeline,
            str(temp_path)
        )

        logger.info(
            f"Summarization completed for {file.filename}"
        )

        return result

    except Exception:
        logger.exception("Pipeline execution failed")
        raise HTTPException(
            status_code=500,
            detail="Pipeline execution failed."
        )

    finally:
        if temp_path.exists():
            temp_path.unlink()
            logger.info(f"Temporary file deleted: {temp_path}")