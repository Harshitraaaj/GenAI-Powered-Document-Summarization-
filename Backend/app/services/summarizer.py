# import json
# import time
# import dotenv
# import boto3
# from typing import Dict, Any, List
# from botocore.exceptions import ClientError
# from concurrent.futures import ThreadPoolExecutor, as_completed
# from app.prompts.summarizer_prompts import (
#     SYSTEM_PROMPT,
#     CHUNK_SUMMARY_PROMPT,
#     SECTION_SUMMARY_PROMPT,
#     EXECUTIVE_SUMMARY_PROMPT
# )



# dotenv.load_dotenv()

# AWS_REGION = "us-east-1"
# MODEL_ID = "us.meta.llama3-2-11b-instruct-v1:0"

# bedrock_client = boto3.client(
#     service_name="bedrock-runtime",
#     region_name=AWS_REGION
# )

# #Utilities
# MAX_WORKERS = 2  

# def clean_model_output(text: str) -> str:
#     text = text.strip()
#     if text.startswith("```"):
#         text = text.replace("```json", "").replace("```", "").strip()
#     return text


# def safe_json_parse(text: str) -> Dict[str, Any]:
#     if not text:
#         return {"error": "Empty model output"}

#     try:
#         return json.loads(text)
#     except json.JSONDecodeError:
#         return {
#             "error": "Invalid JSON returned by model",
#             "raw_output": text
#         }


# def normalize_summary_fields(parsed: Dict[str, Any]) -> Dict[str, Any]:
#     required_fields = {
#         "summary": "",
#         "tldr": "",
#         "key_points": [],
#         "risks": [],
#         "action_items": []
#     }

#     for field, default in required_fields.items():
#         if field not in parsed:
#             parsed[field] = default

#     return parsed




# #Model Invocation
# def invoke_model(prompt: str, max_tokens=450, temperature=0.2, retries=3) -> str:
#     last_exception = None

#     formatted_prompt = f"""
# <|begin_of_text|>
# <|start_header_id|>system<|end_header_id|>
# {SYSTEM_PROMPT}
# <|eot_id|>
# <|start_header_id|>user<|end_header_id|>
# {prompt}
# <|eot_id|>
# <|start_header_id|>assistant<|end_header_id|>
# """

#     body = {
#         "prompt": formatted_prompt,
#         "max_gen_len": max_tokens,
#         "temperature": temperature,
#         "top_p": 0.9
#     }

#     for attempt in range(retries + 1):
#         try:
#             response = bedrock_client.invoke_model(
#                 modelId=MODEL_ID,
#                 body=json.dumps(body),
#                 contentType="application/json",
#                 accept="application/json"
#             )

#             response_body = json.loads(response["body"].read())
#             content = response_body.get("generation", "")

#             if not content:
#                 raise RuntimeError("Empty model response")

#             return clean_model_output(content)

#         except ClientError as e:
#             last_exception = e
#             error_code = e.response["Error"]["Code"]

#             if error_code in ["ThrottlingException", "TooManyRequestsException"]:
#                 time.sleep(2 ** attempt)
#                 continue

#             time.sleep(2)

#         except Exception as e:
#             last_exception = e
#             time.sleep(2)

#     raise RuntimeError(f"Bedrock invocation failed: {last_exception}")


# #Chunk Level
# def summarize_chunk(chunk: Dict) -> Dict:

#     prompt = CHUNK_SUMMARY_PROMPT.format(
#     content=chunk["content"]
# )

#     output = invoke_model(prompt)
#     parsed = safe_json_parse(output)
#     parsed = normalize_summary_fields(parsed)
#     parsed["chunk_id"] = chunk["chunk_id"]
#     return parsed


# #Section Level
# def summarize_section(section_id: int, chunk_summaries: List[Dict]) -> Dict:
#     combined_text = ""
#     source_chunks = []

#     for c in chunk_summaries:
#         if c.get("summary"):
#             combined_text += f"\nChunk {c['chunk_id']}:\n{c['summary']}\n"
#             source_chunks.append(c["chunk_id"])

#     if not combined_text.strip():
#         return {
#             "section_id": section_id,
#             "summary": "",
#             "tldr": "",
#             "key_points": [],
#             "risks": [],
#             "action_items": [],
#             "source_chunks": []
#         }

#     prompt = prompt = SECTION_SUMMARY_PROMPT.format(
#     content=combined_text
# )

#     output = invoke_model(prompt)
#     parsed = safe_json_parse(output)
#     parsed = normalize_summary_fields(parsed)
#     parsed["section_id"] = section_id
#     parsed["source_chunks"] = source_chunks
#     return parsed


# #Executive Level
# def summarize_executive(section_summaries: List[Dict]) -> Dict:
#     combined_text = ""
#     source_sections = []

#     for s in section_summaries:
#         if s.get("summary"):
#             combined_text += f"\nSection {s['section_id']}:\n{s['summary']}\n"
#             source_sections.append(s["section_id"])

#     if not combined_text.strip():
#         return normalize_summary_fields({
#             "tldr": "",
#             "summary": "",
#             "key_points": [],
#             "risks": [],
#             "action_items": [],
#             "source_sections": []
#         })

#     prompt = prompt = EXECUTIVE_SUMMARY_PROMPT.format(
#     content=combined_text
# )

#     output = invoke_model(prompt, max_tokens=700)
#     parsed = safe_json_parse(output)
#     parsed = normalize_summary_fields(parsed)
#     parsed["source_sections"] = source_sections
#     return parsed

# #Parallel Processing
# def parallel_chunk_summarization(chunks: List[Dict]) -> List[Dict]:
#     results = []

#     with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
#         futures = {
#             executor.submit(summarize_chunk, chunk): chunk["chunk_id"]
#             for chunk in chunks
#         }

#         for future in as_completed(futures):
#             try:
#                 results.append(future.result())
#             except Exception as e:
#                 print("\n❌ Chunk summarization crashed:")
#                 print(e)
#                 raise e

#     results.sort(key=lambda x: x.get("chunk_id", 0))
#     return results


# #Group Helper
# def group_into_sections(chunk_summaries: List[Dict], group_size=6) -> List[List[Dict]]:
#     return [
#         chunk_summaries[i:i + group_size]
#         for i in range(0, len(chunk_summaries), group_size)
#     ]

# #Full Pipeline
# def run_hierarchical_summarization(chunks: List[Dict]) -> Dict:
#     if not chunks:
#         raise ValueError("No chunks provided.")

#     total_chunks = len(chunks)

#     chunk_summaries = parallel_chunk_summarization(chunks)
#     valid_chunks = [c for c in chunk_summaries if c.get("summary")]

#     grouped = group_into_sections(valid_chunks)

#     section_summaries = [
#         summarize_section(i + 1, section)
#         for i, section in enumerate(grouped)
#     ]

#     valid_sections = [s for s in section_summaries if s.get("summary")]

#     executive_summary = summarize_executive(valid_sections)

#     # Processing coverage
#     processing_coverage_percent = round(
#         (len(valid_chunks) / total_chunks) * 100, 2
#     )

#     # Synthesis coverage
#     covered_chunk_ids = []
#     for section in section_summaries:
#         covered_chunk_ids.extend(section.get("source_chunks", []))

#     covered_chunk_ids = list(set(covered_chunk_ids))

#     synthesis_coverage_percent = round(
#         (len(covered_chunk_ids) / total_chunks) * 100, 2
#     )

#     all_chunk_ids = [c["chunk_id"] for c in chunks]
#     missing_chunk_ids = sorted(
#         list(set(all_chunk_ids) - set(covered_chunk_ids))
#     )

#     missing_sections = len(grouped) - len(valid_sections)

#     status = "ok"

#     if synthesis_coverage_percent < 80:
#         status = "low_coverage_warning"

#     if missing_sections > 0:
#         status = "section_missing_warning"

#     metadata = {
#         "total_chunks": total_chunks,
#         "valid_chunks": len(valid_chunks),

#         # Required by schema
#         "coverage_percent": synthesis_coverage_percent,

#         # Advanced metrics
#         "processing_coverage_percent": processing_coverage_percent,
#         "synthesis_coverage_percent": synthesis_coverage_percent,

#         "missing_sections": missing_sections,
#         "status": status,
#         "coverage_details": {
#             "covered_chunk_ids": covered_chunk_ids,
#             "missing_chunk_ids": missing_chunk_ids
#         }
#     }

#     return {
#         "metadata": metadata,
#         "chunk_summaries": chunk_summaries,
#         "section_summaries": section_summaries,
#         "executive_summary": executive_summary
#     }


import json
import time
import dotenv
import boto3
import logging
from typing import Dict, Any, List
from botocore.exceptions import ClientError
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.prompts.summarizer_prompts import (
    SYSTEM_PROMPT,
    CHUNK_SUMMARY_PROMPT,
    SECTION_SUMMARY_PROMPT,
    EXECUTIVE_SUMMARY_PROMPT
)

logger = logging.getLogger(__name__)

dotenv.load_dotenv()

AWS_REGION = "us-east-1"
MODEL_ID = "us.meta.llama3-2-11b-instruct-v1:0"

bedrock_client = boto3.client(
    service_name="bedrock-runtime",
    region_name=AWS_REGION
)

#Utilities
MAX_WORKERS = 2  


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
            "raw_output": text
        }


def normalize_summary_fields(parsed: Dict[str, Any]) -> Dict[str, Any]:
    required_fields = {
        "summary": "",
        "tldr": "",
        "key_points": [],
        "risks": [],
        "action_items": []
    }

    for field, default in required_fields.items():
        if field not in parsed:
            parsed[field] = default

    return parsed



#Model Invocation
def invoke_model(prompt: str, max_tokens=450, temperature=0.2, retries=3) -> str:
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
        "top_p": 0.9
    }

    start_time = time.time()

    for attempt in range(retries + 1):
        try:
            response = bedrock_client.invoke_model(
                modelId=MODEL_ID,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json"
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

            if error_code in ["ThrottlingException", "TooManyRequestsException"]:
                time.sleep(2 ** attempt)
                continue

            time.sleep(2)

        except Exception as e:
            last_exception = e
            logger.exception("Model invocation failed")
            time.sleep(2)

    logger.error("Bedrock invocation failed after retries")
    raise RuntimeError(f"Bedrock invocation failed: {last_exception}")


#Chunk Level
def summarize_chunk(chunk: Dict) -> Dict:

    logger.info(f"Summarizing chunk {chunk['chunk_id']}")

    prompt = CHUNK_SUMMARY_PROMPT.format(
        content=chunk["content"]
    )

    output = invoke_model(prompt)
    parsed = safe_json_parse(output)
    parsed = normalize_summary_fields(parsed)
    parsed["chunk_id"] = chunk["chunk_id"]

    return parsed


#Section Level
def summarize_section(section_id: int, chunk_summaries: List[Dict]) -> Dict:

    logger.info(f"Generating section summary {section_id}")

    combined_text = ""
    source_chunks = []

    for c in chunk_summaries:
        if c.get("summary"):
            combined_text += f"\nChunk {c['chunk_id']}:\n{c['summary']}\n"
            source_chunks.append(c["chunk_id"])

    if not combined_text.strip():
        logger.warning(f"Section {section_id} has no valid content")
        return {
            "section_id": section_id,
            "summary": "",
            "tldr": "",
            "key_points": [],
            "risks": [],
            "action_items": [],
            "source_chunks": []
        }

    prompt = SECTION_SUMMARY_PROMPT.format(
        content=combined_text
    )

    output = invoke_model(prompt)
    parsed = safe_json_parse(output)
    parsed = normalize_summary_fields(parsed)
    parsed["section_id"] = section_id
    parsed["source_chunks"] = source_chunks

    return parsed


#Executive Level
def summarize_executive(section_summaries: List[Dict]) -> Dict:

    logger.info("Generating executive summary")

    combined_text = ""
    source_sections = []

    for s in section_summaries:
        if s.get("summary"):
            combined_text += f"\nSection {s['section_id']}:\n{s['summary']}\n"
            source_sections.append(s["section_id"])

    if not combined_text.strip():
        logger.warning("Executive summary skipped — empty input")
        return normalize_summary_fields({
            "tldr": "",
            "summary": "",
            "key_points": [],
            "risks": [],
            "action_items": [],
            "source_sections": []
        })

    prompt = EXECUTIVE_SUMMARY_PROMPT.format(
        content=combined_text
    )

    output = invoke_model(prompt, max_tokens=700)
    parsed = safe_json_parse(output)
    parsed = normalize_summary_fields(parsed)
    parsed["source_sections"] = source_sections

    return parsed


#Parallel Processing
def parallel_chunk_summarization(chunks: List[Dict]) -> List[Dict]:

    logger.info(
        f"Starting parallel chunk summarization | workers={MAX_WORKERS}"
    )

    results = []

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(summarize_chunk, chunk): chunk["chunk_id"]
            for chunk in chunks
        }

        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as e:
                logger.exception("Chunk summarization crashed")
                raise e

    results.sort(key=lambda x: x.get("chunk_id", 0))

    logger.info("Parallel chunk summarization completed")

    return results


#Group Helper
def group_into_sections(chunk_summaries: List[Dict], group_size=6) -> List[List[Dict]]:
    return [
        chunk_summaries[i:i + group_size]
        for i in range(0, len(chunk_summaries), group_size)
    ]


#Full Pipeline
def run_hierarchical_summarization(chunks: List[Dict]) -> Dict:

    logger.info("Hierarchical summarization started")

    if not chunks:
        logger.error("No chunks provided")
        raise ValueError("No chunks provided.")

    total_chunks = len(chunks)

    chunk_summaries = parallel_chunk_summarization(chunks)
    valid_chunks = [c for c in chunk_summaries if c.get("summary")]

    logger.info(f"Valid chunk summaries: {len(valid_chunks)}/{total_chunks}")

    grouped = group_into_sections(valid_chunks)

    section_summaries = [
        summarize_section(i + 1, section)
        for i, section in enumerate(grouped)
    ]

    valid_sections = [s for s in section_summaries if s.get("summary")]

    executive_summary = summarize_executive(valid_sections)

    logger.info("Hierarchical summarization completed")

    # Processing coverage
    processing_coverage_percent = round(
        (len(valid_chunks) / total_chunks) * 100, 2
    )

    # Synthesis coverage
    covered_chunk_ids = []
    for section in section_summaries:
        covered_chunk_ids.extend(section.get("source_chunks", []))

    covered_chunk_ids = list(set(covered_chunk_ids))

    synthesis_coverage_percent = round(
        (len(covered_chunk_ids) / total_chunks) * 100, 2
    )

    all_chunk_ids = [c["chunk_id"] for c in chunks]
    missing_chunk_ids = sorted(
        list(set(all_chunk_ids) - set(covered_chunk_ids))
    )

    missing_sections = len(grouped) - len(valid_sections)

    status = "ok"

    if synthesis_coverage_percent < 80:
        status = "low_coverage_warning"

    if missing_sections > 0:
        status = "section_missing_warning"

    metadata = {
        "total_chunks": total_chunks,
        "valid_chunks": len(valid_chunks),

        # Required by schema
        "coverage_percent": synthesis_coverage_percent,

        # Advanced metrics
        "processing_coverage_percent": processing_coverage_percent,
        "synthesis_coverage_percent": synthesis_coverage_percent,

        "missing_sections": missing_sections,
        "status": status,
        "coverage_details": {
            "covered_chunk_ids": covered_chunk_ids,
            "missing_chunk_ids": missing_chunk_ids
        }
    }

    return {
        "metadata": metadata,
        "chunk_summaries": chunk_summaries,
        "section_summaries": section_summaries,
        "executive_summary": executive_summary
    }