"""
ADK tool for fetching web content.
Replaces FetchMCP — agents call this to retrieve product pages and reviews.
"""
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tools.tracing import traced_tool

# Raw pages (esp. e-commerce listings) can carry megabytes of markup/scripts
# that blow past the LLM's context window. Cap the returned text so a single
# fetch can never dominate the pipeline's token budget.
MAX_CHARS = 20_000

# Amazon/Flipkart (and similar) reject requests that don't look like a real
# browser — a bare "PIC-Agent/1.0" User-Agent gets a 403/503 block page instead
# of the listing. A realistic Chrome UA plus the headers a browser normally
# sends gets past that first-line bot check.
_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

# Sites like Amazon/Flipkart often answer a transient block or rate-limit with
# 429/503 rather than a hard failure — a couple of backed-off retries clears
# most of those without giving up on a fetchable page.
_session = requests.Session()
_session.headers.update(_BROWSER_HEADERS)
_retry = Retry(
    total=2,
    backoff_factor=1.0,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"],
)
_session.mount("https://", HTTPAdapter(max_retries=_retry))
_session.mount("http://", HTTPAdapter(max_retries=_retry))

# Substrings that show up on interstitial bot-check / CAPTCHA pages instead of
# real content — surfacing this distinctly (rather than an opaque parse of the
# challenge page) tells the calling agent to fall back to another source.
_BLOCK_MARKERS = (
    "Enter the characters you see below",  # Amazon CAPTCHA
    "Type the characters you see in this image",
    "Sorry, we just need to make sure you're not a robot",
    "Click the button below to continue shopping",  # Amazon soft interstitial
    "To discuss automated access to Amazon data",
    "api-services-support@amazon.com",
    "Access Denied",
    "Robot Check",
    "captcha",
    "Pardon Our Interruption",  # Flipkart/Akamai bot check
)


@traced_tool
def fetch_url(url: str, timeout: int = 15) -> str:
    """
    Fetch a URL and return its readable text content (HTML tags stripped).

    Sends browser-like headers and retries transient errors so e-commerce
    sites (Amazon, Flipkart) that block bare/non-browser requests can
    generally still be fetched.

    Args:
        url:     The URL to fetch.
        timeout: Request timeout in seconds (default 15).

    Returns:
        Plain-text content, truncated to MAX_CHARS, or an error message
        prefixed with 'ERROR:'.
    """
    try:
        resp = _session.get(url, timeout=timeout)
        resp.raise_for_status()
        raw = resp.text
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "?"
        return f"ERROR: HTTP {status} fetching {url}"
    except requests.RequestException as exc:
        return f"ERROR: {exc}"

    soup = BeautifulSoup(raw, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)

    # Check for block/CAPTCHA markers BEFORE the word-count filter below — many markers
    # (e.g. "captcha", "Access Denied", "Robot Check") are short standalone lines that the
    # >3-word filter would otherwise strip out first, hiding the block from detection.
    if any(marker.lower() in text.lower() for marker in _BLOCK_MARKERS):
        return f"ERROR: blocked by bot/CAPTCHA check fetching {url} — try a different source"

    text = "\n".join(line for line in text.splitlines() if len(line.split()) > 3)

    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n...[truncated, {len(text) - MAX_CHARS} more chars]"
    return text
