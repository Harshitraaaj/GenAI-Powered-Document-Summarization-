import json
import time
import boto3
import logging
from typing import Dict, Any, List
from botocore.exceptions import ClientError
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.prompts.summarizer_prompts import (
    SYSTEM_PROMPT,
    CHUNK_SUMMARY_PROMPT,
    SECTION_SUMMARY_PROMPT,
    EXECUTIVE_SUMMARY_PROMPT,
)

from app.core.config import (
    AWS_REGION,
    BEDROCK_MODEL_ID,
    MODEL_MAX_TOKENS,
    EXECUTIVE_MAX_TOKENS,
    MODEL_TEMPERATURE,
    MODEL_TOP_P,
    MODEL_RETRIES,
    RETRY_BASE_DELAY,
    MAX_WORKERS,
    SECTION_GROUP_SIZE,
    LOW_COVERAGE_THRESHOLD,
)

logger = logging.getLogger(__name__)


bedrock_client = boto3.client(service_name="bedrock-runtime", region_name=AWS_REGION)


# utilities
def clean_model_output(text: str) -> str:
    text = text.strip()

    if text.startswith("```"):
        text = text.replace("```json", "").replace("```", "").strip()

    return text


def safe_json_parse(text: str) -> Dict[str, Any]:

    if not text:
        logger.warning("Empty model output received")
        return {"error": "Empty model output"}

    try:
        return json.loads(text)

    except json.JSONDecodeError:
        logger.error("Invalid JSON returned by model")
        return {
            "error": "Invalid JSON returned by model",
            "raw_output": text,
        }


def normalize_summary_fields(parsed: Dict[str, Any]) -> Dict[str, Any]:

    required_fields = {
        "summary": "",
        "tldr": "",
        "key_points": [],
        "risks": [],
        "action_items": [],
    }

    for field, default in required_fields.items():
        parsed.setdefault(field, default)

    return parsed


# Model Invocation
def invoke_model(
    prompt: str,
    max_tokens: int = MODEL_MAX_TOKENS,
    temperature: float = MODEL_TEMPERATURE,
    retries: int = MODEL_RETRIES,
) -> str:

    last_exception = None

    logger.info("Invoking Bedrock model")

    formatted_prompt = f"""
<|begin_of_text|>
<|start_header_id|>system<|end_header_id|>
{SYSTEM_PROMPT}
<|eot_id|>
<|start_header_id|>user<|end_header_id|>
{prompt}
<|eot_id|>
<|start_header_id|>assistant<|end_header_id|>
"""

    body = {
        "prompt": formatted_prompt,
        "max_gen_len": max_tokens,
        "temperature": temperature,
        "top_p": MODEL_TOP_P,
    }

    start_time = time.time()

    for attempt in range(retries + 1):
        try:
            response = bedrock_client.invoke_model(
                modelId=BEDROCK_MODEL_ID,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json",
            )

            latency = round(time.time() - start_time, 2)
            logger.info(f"Bedrock response received | latency={latency}s")

            response_body = json.loads(response["body"].read())
            content = response_body.get("generation", "")

            if not content:
                raise RuntimeError("Empty model response")

            return clean_model_output(content)

        except ClientError as e:
            last_exception = e
            logger.warning(f"Bedrock ClientError: {e}")

            error_code = e.response["Error"]["Code"]

            if error_code in (
                "ThrottlingException",
                "TooManyRequestsException",
            ):
                time.sleep(RETRY_BASE_DELAY**attempt)
                continue

            time.sleep(RETRY_BASE_DELAY)

        except Exception as e:
            last_exception = e
            logger.exception("Model invocation failed")
            time.sleep(RETRY_BASE_DELAY)

    logger.error("Bedrock invocation failed after retries")
    raise RuntimeError(f"Bedrock invocation failed: {last_exception}")


# Chunk Level
def summarize_chunk(chunk: Dict) -> Dict:

    logger.info(f"Summarizing chunk {chunk['chunk_id']}")

    prompt = CHUNK_SUMMARY_PROMPT.format(content=chunk["content"])

    output = invoke_model(prompt)

    parsed = normalize_summary_fields(safe_json_parse(output))

    parsed["chunk_id"] = chunk["chunk_id"]

    return parsed


# Section Level
def summarize_section(
    section_id: int,
    chunk_summaries: List[Dict],
) -> Dict:

    logger.info(f"Generating section summary {section_id}")

    combined_text = ""
    source_chunks = []

    for c in chunk_summaries:
        if c.get("summary"):
            combined_text += f"\nChunk {c['chunk_id']}:\n{c['summary']}\n"
            source_chunks.append(c["chunk_id"])

    if not combined_text.strip():
        logger.warning(f"Section {section_id} empty")

        return {
            "section_id": section_id,
            "summary": "",
            "tldr": "",
            "key_points": [],
            "risks": [],
            "action_items": [],
            "source_chunks": [],
        }

    prompt = SECTION_SUMMARY_PROMPT.format(content=combined_text)

    output = invoke_model(prompt)

    parsed = normalize_summary_fields(safe_json_parse(output))

    parsed["section_id"] = section_id
    parsed["source_chunks"] = source_chunks

    return parsed


# Executive Summary
def summarize_executive(
    section_summaries: List[Dict],
) -> Dict:

    logger.info("Generating executive summary")

    combined_text = ""
    source_sections = []

    for s in section_summaries:
        if s.get("summary"):
            combined_text += f"\nSection {s['section_id']}:\n{s['summary']}\n"
            source_sections.append(s["section_id"])

    if not combined_text.strip():
        logger.warning("Executive summary skipped")

        return normalize_summary_fields({"source_sections": []})

    prompt = EXECUTIVE_SUMMARY_PROMPT.format(content=combined_text)

    output = invoke_model(
        prompt,
        max_tokens=EXECUTIVE_MAX_TOKENS,
    )

    parsed = normalize_summary_fields(safe_json_parse(output))

    parsed["source_sections"] = source_sections

    return parsed


# Parallel Chunk Processing
def parallel_chunk_summarization(
    chunks: List[Dict],
) -> List[Dict]:

    logger.info(f"Parallel chunk summarization | workers={MAX_WORKERS}")

    results = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(summarize_chunk, chunk): chunk["chunk_id"]
            for chunk in chunks
        }

        for future in as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda x: x["chunk_id"])

    return results


# Section Grouping
def group_into_sections(
    chunk_summaries: List[Dict],
    group_size: int = SECTION_GROUP_SIZE,
):

    return [
        chunk_summaries[i : i + group_size]
        for i in range(
            0,
            len(chunk_summaries),
            group_size,
        )
    ]


# Hierarchical Pipeline
def run_hierarchical_summarization(
    chunks: List[Dict],
) -> Dict:

    logger.info("Hierarchical summarization started")

    if not chunks:
        raise ValueError("No chunks provided")

    total_chunks = len(chunks)

    chunk_summaries = parallel_chunk_summarization(chunks)
    valid_chunks = [c for c in chunk_summaries if c.get("summary")]

    grouped = group_into_sections(valid_chunks)

    section_summaries = [summarize_section(i + 1, sec) for i, sec in enumerate(grouped)]

    valid_sections = [s for s in section_summaries if s.get("summary")]

    executive_summary = summarize_executive(valid_sections)

    covered_chunk_ids = list(
        {cid for s in section_summaries for cid in s.get("source_chunks", [])}
    )

    synthesis_coverage_percent = round(
        (len(covered_chunk_ids) / total_chunks) * 100,
        2,
    )

    missing_sections = len(grouped) - len(valid_sections)

    status = "ok"

    if synthesis_coverage_percent < LOW_COVERAGE_THRESHOLD:
        status = "low_coverage_warning"

    if missing_sections > 0:
        status = "section_missing_warning"

    metadata = {
        "total_chunks": total_chunks,
        "valid_chunks": len(valid_chunks),
        "coverage_percent": synthesis_coverage_percent,
        "missing_sections": missing_sections,
        "status": status,
        "coverage_details": {
            "covered_chunk_ids": covered_chunk_ids,
            "missing_chunk_ids": list(
                set(c["chunk_id"] for c in chunks) - set(covered_chunk_ids)
            ),
        },
    }

    return {
        "metadata": metadata,
        "chunk_summaries": chunk_summaries,
        "section_summaries": section_summaries,
        "executive_summary": executive_summary,
    }
