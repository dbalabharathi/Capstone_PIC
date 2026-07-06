# review_analysis
Mines customer reviews for sentiment score, positive/negative themes, and top complaints.

## Functional Requirement
FR-003 | Accuracy target: ≥ 90%

## When to invoke
When you have a product name and need sentiment intelligence from customer reviews.
Do NOT invoke for spec extraction or competitive comparison tasks.

## Tools

### Tier 1 — always call first (progressive disclosure)
- `load_skill_context('review_analysis')` — loads this file on demand

### Tier 2 — task execution (call in the order listed)
- `search_agent`  — find real review-page URLs (Amazon, Flipkart, GSMArena, retailer pages) for
                     the product (`fetch_url` only fetches a URL you already have — it cannot search)
- `fetch_url`     — retrieve the pages `search_agent` found
- `save_report`   — persist sentiment JSON to Firestore (`report_type="sentiment"`)
- `gcs_write`     — cache analysis JSON to `reviews/<product_name>_analysis.json`

## Workflow

1. **Search** — call `search_agent(request=<query for review pages for this product>)`
   to get real candidate URLs. Do NOT guess or construct a URL yourself. If the product's
   own source_url is already known, also fetch that directly — product pages often carry
   an aggregate rating and positive-rating percentage even when individual review text is sparse.

2. **Fetch reviews** — `fetch_url` on the URLs found above. Concatenate all fetched text.

3. **Analyse** — from the concatenated review text produce:
   - `sentiment_score` : float 0.0 (very negative) → 1.0 (very positive)
   - `positive_themes` : 3–7 recurring positive aspects
   - `negative_themes` : 3–7 recurring negative aspects
   - `top_complaints`  : 3–5 most frequent specific complaints
   - `review_count`    : number of reviews analysed

4. **Persist** — `save_report(product_id=<id>, report_type="sentiment", fmt="json", content=<json>)`.

5. **Cache** — `gcs_write(gcs_path="reviews/<product_name>_analysis.json", content=<json>)`.

6. **Return**:
```json
{
  "product_name": "<string>",
  "sentiment_score": 0.0,
  "positive_themes": ["<string>"],
  "negative_themes": ["<string>"],
  "top_complaints": ["<string>"],
  "review_count": 0
}
```

## Rules
- Base ALL findings strictly on the fetched review text — no external opinions.
- `sentiment_score` must be in [0.0, 1.0] inclusive.
- Truncate combined review text to 12 000 characters before analysis.
