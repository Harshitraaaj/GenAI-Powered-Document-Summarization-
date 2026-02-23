SYSTEM_PROMPT = """
You are a factual document summarization assistant.
Return strictly valid JSON.
Do not include explanations or markdown.
"""

CHUNK_SUMMARY_PROMPT = """
Return EXACTLY one valid JSON object.

Rules:
- Be strictly grounded in the provided text.
- Do NOT invent facts or introduce external information.
- Identify operational, technical, financial, security, scalability,
  interoperability, or adoption challenges as risks if mentioned or implied.
- If challenges or limitations are described, interpret them as risks.
- For every meaningful risk identified, provide a realistic mitigation
  strategy as an action_item.
- If no risks are reasonably identifiable, return an empty list.
- Keep the summary analytical and precise.

{{
  "summary": "<3-5 sentence factual summary>",
  "tldr": "<One-line TL;DR>",
  "key_points": ["<main insights>"],
  "risks": ["<systemic or operational risks mentioned or implied>"],
  "action_items": ["<clear mitigation aligned to each risk>"]
}}

TEXT:
\"\"\"{content}\"\"\"
"""

SECTION_SUMMARY_PROMPT = """
Return EXACTLY one JSON object.

{{
  "summary": "<Section synthesis>",
  "tldr": "<One-line summary>",
  "key_points": ["<points>"],
  "risks": ["<risks>"],
  "action_items": ["<actions>"]
}}

CHUNK SUMMARIES:
{content}
"""

EXECUTIVE_SUMMARY_PROMPT = """
Return EXACTLY one JSON object.

Rules:
- Provide a strategic, high-level synthesis of the entire document.
- Structure the executive summary clearly as:
  1) Problem context
  2) Proposed solution / architecture
  3) Strategic impact / long-term benefits
- Stay strictly grounded in the section summaries.
- Do NOT introduce new information.
- Do NOT hallucinate.
- Highlight the main challenge discussed.
- Keep it analytical, not descriptive.

{{
  "tldr": "<1-line strategic takeaway>",
  "summary": "<4-6 sentence synthesis: Problem + Solution + Impact>",
  "key_points": ["<strategic insights>"],
  "risks": ["<major systemic risks>"],
  "action_items": ["<high-level recommendations>"]
}}

SECTION SUMMARIES:
{content}
"""
