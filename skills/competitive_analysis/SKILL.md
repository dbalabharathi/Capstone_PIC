# competitive_analysis
Feature gap matrix comparing our product vs a competitor, with actionable recommendations.

## Functional Requirement
FR-004 | Report completeness: 100%

## When to invoke
When you have specs for two products and need a structured winner/gap/recommendation output.
Do NOT invoke without both products' specs already extracted by spec_extraction.

## Tools

### Tier 1 — always call first (progressive disclosure)
- `load_skill_context('competitive_analysis')` — loads this file on demand

### Tier 2 — task execution (call in the order listed)
- `get_spec`     — retrieve spec JSON for a product by product_id (call for both products)
- `save_report`  — persist comparison JSON (`report_type="competitor_comparison"`)
- `gcs_write`    — cache to `reports/<our>_vs_<comp>_comparison.json`

### Tier 3 — conditional only
- `gcs_read` — only to check whether a cached comparison already exists

## Workflow

1. **Load specs** — `get_spec(product_id=<our_id>)` and `get_spec(product_id=<comp_id>)`,
   or use spec dicts if provided directly.

2. **Compare** — for each spec field present in the two retrieved spec dicts
   (the field set depends on the product's category — e.g. sensor/wifi/gps/adas/storage
   for cameras, battery_life/driver_size/bluetooth_version/anc/water_resistance for TWS;
   do not assume it's always the camera field set):
   - Set `"winner"` to `"ours"`, `"theirs"`, or `"tie"`.
   - Both `"unknown"` → always `"tie"`.

3. **Gap analysis** — list every area where the competitor leads (`"winner": "theirs"`).

4. **Recommendations** — one concrete, actionable suggestion per identified gap.

5. **Persist** — `save_report(product_id=<our_id>, report_type="competitor_comparison", fmt="json", content=<json>)`.

6. **Cache** — `gcs_write(gcs_path="reports/<our>_vs_<comp>_comparison.json", content=<json>)`.

7. **Return**:
```json
{
  "our_product": "<string>",
  "competitor": "<string>",
  "comparison_matrix": {
    "<feature>": { "ours": "<string>", "theirs": "<string>", "winner": "ours|theirs|tie" }
  },
  "gap_analysis": ["<string>"],
  "recommendations": ["<string>"]
}
```

## Rules
- Use ONLY the spec data provided — never add external knowledge.
- `gap_analysis` and `recommendations` must each have at least one entry.
- Do not fabricate spec values that weren't returned by `get_spec`.
