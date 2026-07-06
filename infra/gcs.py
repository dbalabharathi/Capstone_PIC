"""
Google Cloud Storage client — replaces local filesystem MCP.
Bucket layout mirrors the old data/ directory:
  specs/    — cached product pages and extracted spec JSONs
  reviews/  — cached review pages and analysis JSONs
  reports/  — generated Markdown and JSON reports
  pdf/      — ingested PDF documents
"""
from __future__ import annotations

import os
from pathlib import PurePosixPath

from google.cloud import storage

_client: storage.Client | None = None
BUCKET_NAME = os.environ.get("GCS_BUCKET", "pic-data")


def get_client() -> storage.Client:
    global _client
    if _client is None:
        _client = storage.Client(project=os.environ["GCP_PROJECT_ID"])
    return _client


def _bucket() -> storage.Bucket:
    return get_client().bucket(BUCKET_NAME)


def write(gcs_path: str, content: str, content_type: str = "application/json") -> str:
    """Upload text content to GCS. Returns the gs:// URI."""
    blob = _bucket().blob(gcs_path)
    blob.upload_from_string(content, content_type=content_type)
    return f"gs://{BUCKET_NAME}/{gcs_path}"


def read(gcs_path: str) -> str:
    """Download text content from GCS."""
    blob = _bucket().blob(gcs_path)
    return blob.download_as_text(encoding="utf-8")


def exists(gcs_path: str) -> bool:
    return _bucket().blob(gcs_path).exists()


def list_prefix(prefix: str) -> list[str]:
    """List all blob names under a GCS prefix."""
    return [b.name for b in get_client().list_blobs(BUCKET_NAME, prefix=prefix)]


def write_bytes(gcs_path: str, data: bytes, content_type: str = "application/octet-stream") -> str:
    blob = _bucket().blob(gcs_path)
    blob.upload_from_string(data, content_type=content_type)
    return f"gs://{BUCKET_NAME}/{gcs_path}"
