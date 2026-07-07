# report_generation
Synthesizes specs, sentiment, and competitive analysis into a polished executive report.

## Functional Requirement
FR-005 | Report completeness target: 100%

## When to invoke
As the final pipeline step, after spec_extraction, review_analysis, and competitive_analysis
have all completed for the product. Do NOT invoke without specs and sentiment data.

## Tools

### Tier 1 — always call first (progressive disclosure)
- `load_skill_context('report_generation')` — loads this file on demand

### Tier 2 — task execution (call in the order listed)
- `save_report`  — persist report twice: once with `fmt="markdown"`, once with `fmt="json"`
- `gcs_write`    — cache both files to GCS (see paths below)

### Tier 3 — conditional only
- `list_reports` — only to check whether a report already exists before regenerating
- `gcs_read`     — only to retrieve a previously cached draft
- `write_file` (local filesystem, via MCP) — REQUIRED, not optional, whenever the
  user's request asks for a local copy of the report (e.g. "save a local copy",
  "also write it to disk"). Do not skip this step once that condition is met —
  producing the markdown text without actually calling write_file does not satisfy
  the request.

## Workflow

1. **Receive inputs**: `product_name`, `specs` dict, `sentiment` dict, optional `comparison` dict.

2. **Compose** the report with ALL of these sections
   (skip "Competitive Position" only when no comparison data was provided):
   - **Executive Summary** (2–3 sentences)
   - **Specifications Overview**
   - **Customer Sentiment** (include the numeric score)
   - **Competitive Position**
   - **Top Recommendations** (3–5 bullet points)

3. **Format** — output Markdown first, then the exact delimiter `<<<JSON>>>`, then the JSON.

4. **Persist** — call `save_report` twice:
   - `save_report(product_id=<id>, report_type="executive", fmt="markdown", content=<md>)`
   - `save_report(product_id=<id>, report_type="executive", fmt="json", content=<json_string>)`

5. **Cache** — call `gcs_write` twice, and keep the exact `gs://...` string each call
   returns — you will need both verbatim in step 7, not a reconstructed guess:
   - `gcs_write(gcs_path="reports/<product_name>_executive.md", content=<md>)`
   - `gcs_write(gcs_path="reports/<product_name>_executive.json", content=<json_string>)`

6. **Local export (only when requested)** — if the user's request asked for a local
   copy, call `write_file(path="reports/<product_name>_executive.md", content=<md>)`
   now, before returning. This is a required step under that condition, not a
   best-effort extra.

7. **Return**:
```json
{
  "markdown": "<md string>",
  "report_json": {
    "product_name": "<string>",
    "executive_summary": "<string>",
    "specifications": {},
    "sentiment": { "score": 0.0, "positive_themes": [], "negative_themes": [], "top_complaints": [] },
    "competitive_position": {} ,
    "recommendations": ["<string>"]
  },
  "gcs_locations": ["<exact gs:// URI returned by the markdown gcs_write call>",
                     "<exact gs:// URI returned by the json gcs_write call>"]
}
```

## Rules
- All JSON keys in the schema above are REQUIRED — omitting any key means the report is incomplete.
- `competitive_position` may be `null` only when no comparison data was provided.
- `recommendations` must have at least one entry.
- `sentiment.score` must be a float in [0.0, 1.0].
- `gcs_locations` MUST be copied verbatim from the `gcs_write` tool results, never
  constructed or guessed — the bucket name is environment-specific and not fixed.
