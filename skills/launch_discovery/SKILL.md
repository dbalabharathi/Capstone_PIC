# launch_discovery
Discovers a product (or products for a category/brand) within a time window, and determines
its brand and category from what's actually found — the caller does not need to supply them.

## Functional Requirement
FR-001

## When to invoke
At the start of the PIC pipeline when given a product name (preferred), or a category/brand,
plus a timeline. Do NOT invoke for spec extraction, review analysis, or report generation.

## Tools

### Tier 1 — always call first (progressive disclosure)
- `load_skill_context('launch_discovery')` — loads this file on demand

### Tier 2 — task execution (call in the order listed)
- `search_agent`   — find real, currently-indexed URLs for product listings and press releases
                      (`fetch_url` only fetches a URL you already have — it cannot search)
- `fetch_url`      — retrieve the pages `search_agent` found
- `save_product`   — persist each discovered product to Firestore
- `gcs_write`      — cache discovery JSON to `specs/<brand>_<category>_discovery.json`

### Tier 3 — conditional only
- `list_products` — only to check whether a product was already saved before calling save_product

## Workflow

1. **Search** — call `search_agent(request=<query>)` to get real candidate URLs. Do NOT guess
   or construct a URL yourself.

   - If given a **complete product name**, search for that name as-is first, but be flexible
     about matching it against what search actually returns — real listings routinely differ
     from how a user typed the name (spacing: "HiveDashCam" vs "Hive Dashcam"; brand prefix
     included or dropped; minor punctuation, capitalization, or word-order differences; a
     model number written with or without a space/hyphen). Treat a result as a match if the
     brand and model identifiers are clearly the same product, even if the surface string
     isn't identical. Do not discard a strong candidate purely on a formatting mismatch.
   - Prefer marketplace listings — they reliably state brand, category, and specs in one
     place. Ask for them in plain language rather than `site:` search operators (grounded
     search does not reliably honor those): e.g. `"<product name> amazon"` and, as a separate
     call, `"<product name> flipkart"`. Fall back to the brand's own site or press coverage
     only if no marketplace listing surfaces from either.
   - If given a category/brand instead of a specific name, search broadly for that
     category/brand as before.

2. **Fetch** — `fetch_url` on the URLs `search_agent` returned. Brand/category storefront and
   listing pages (e.g. "Shop IP Cameras — Brand Store") rarely name a specific model or launch
   date — if that's all you get, do NOT stop there. Pick the specific model names mentioned
   (if any) and run a second, narrower `search_agent` call for each — vary the phrasing (e.g.
   drop/add spacing in the model name, try `"<brand> <model> amazon"`, `"<brand> <model>
   flipkart"`, `"<brand> <model> launch date specifications"`) rather than repeating the same
   query — then `fetch_url` those individual product pages.

3. **Parse** — identify the specific product(s) from the fetched content, including its
   **brand** and **category** (infer these from the listing/breadcrumbs/title if not already
   known — e.g. a page under "Dashcams" or titled "... Dashcam ..." implies category="Dashcam").
   A launch date is nice to have but not mandatory — if the page confirms this is a real,
   currently-sold product but doesn't state an exact launch date, still report it with
   `launch_date=""` rather than discarding it. Only discard candidates you cannot confirm are
   real, named products (i.e. category pages with no specific model named).

4. **Persist** — for each discovered product call:
   `save_product(name=<name>, brand=<brand>, category=<category>, launch_date=<date>, source_url=<url>)`.
   Use a consistent, singular category label (e.g. `"Dashcam"`, not `"Dashcams"` or `"DashCam"`)
   so later lookups by category match reliably.

5. **Cache** — `gcs_write(gcs_path="specs/<brand>_<category>_discovery.json", content=<json>)`.

6. **Return**:
```json
{
  "products": [
    { "name": "<string>", "brand": "<string>", "category": "<string>",
      "launch_date": "<YYYY-MM-DD or empty string>", "source_url": "<string>", "product_id": "<string>" }
  ],
  "total_found": 0,
  "query_meta": { "category": "<string>", "brand": "<string>", "timeline": "<string>" }
}
```

## Rules
- Never fabricate product names, brands, or categories. Only report values with evidence from
  fetched content.
- If launch date is uncertain, set it to an empty string (not null, not a guess).
- Pass the exact timeline string (e.g. `"30d"`) through to `query_meta`.
- HARD REQUIREMENT: you MUST call `search_agent` at least twice before returning `total_found: 0`
  — once with the marketplace-biased query (Amazon/Flipkart) and once more with a rephrased or
  narrower query (e.g. targeting a specific model name, or dropping/adjusting spacing in the
  product name). A single search attempt, or a single formatting variant that returns nothing,
  is NEVER sufficient grounds to report zero products. Only return `total_found: 0` if multiple
  differently-phrased searches all fail to surface any specific, real product.
