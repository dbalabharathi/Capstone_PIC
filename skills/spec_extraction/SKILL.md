# spec_extraction
Extracts structured product specifications from product pages with zero hallucination.

## Functional Requirement
FR-002 | Accuracy target: ≥ 95% | Hallucination rate: < 2%

## When to invoke
When you have a product URL or raw page text and need structured spec fields for the
product's category (see the field table below). Do NOT invoke for sentiment or
comparison tasks.

## Tools

### Tier 1 — always call first (progressive disclosure)
- `load_skill_context('spec_extraction')` — loads this file on demand; already done if you are reading this

### Tier 2 — task execution (call in the order listed)
- `fetch_url`   — retrieve the live product page
- `save_spec`   — persist extracted specs to Firestore
- `gcs_write`   — cache the spec JSON to `specs/<product_name>.json`

### Tier 3 — conditional only
- `get_spec`  — only if confirming an existing spec before overwriting
- `gcs_read`  — only if checking whether a cached spec already exists

## Workflow

1. **Fetch** — `fetch_url(url=<source_url>)`.

2. **Pick the field set for the product's category**, then extract ONLY those fields:

   | Category | Fields |
   |---|---|
   | IP Camera, Dashcam | `sensor`, `wifi`, `gps`, `adas`, `storage` |
   | TWS | `battery_life`, `driver_size`, `bluetooth_version`, `anc`, `water_resistance` |
   | Smartwatch | `battery_life`, `display`, `gps`, `water_resistance`, `sensors` |
   | anything else | fall back to the IP Camera / Dashcam field set above |

   Field meanings:
   - `sensor`            : image sensor size, type, and resolution
   - `wifi`               : WiFi standard and frequency bands
   - `gps`                 : GPS support description
   - `adas`               : Advanced Driver Assistance System features
   - `storage`           : local storage type and max capacity
   - `battery_life`      : rated playtime/battery life (buds + case, or watch, as applicable)
   - `driver_size`        : driver diameter and type
   - `bluetooth_version` : Bluetooth standard/version
   - `anc`                 : active noise cancellation / ENC support
   - `water_resistance`  : IP rating or water/sweat resistance claim
   - `display`            : screen type, size, and resolution
   - `sensors`            : onboard health/motion sensors (heart rate, SpO2, accelerometer, etc.)

3. **Persist** — `save_spec(product_id=<id>, spec_json=<json_string>)`.

4. **Cache** — `gcs_write(gcs_path="specs/<product_name>.json", content=<json_string>)`.

5. **Return** (keys match the field set chosen in step 2):
```json
{
  "product_name": "<string>",
  "product_id": "<string>",
  "<field>": "<string or 'unknown'>"
}
```

## Rules
- NEVER hallucinate or infer specification values.
- Any unconfirmed field must be exactly the string `"unknown"` — not null, not empty, not a guess.
- Do not add fields beyond the category's field set above.
- Truncate source text to 8 000 characters before analysis.
