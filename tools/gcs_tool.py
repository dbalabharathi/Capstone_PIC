"""
ADK tools for Google Cloud Storage.
These are plain Python functions decorated with google-adk tool conventions.
Agents call these to read/write files in GCS.
"""
from infra.gcs import read, write, exists, list_prefix
from tools.tracing import traced_tool


@traced_tool
def gcs_read(gcs_path: str) -> str:
    """
    Read text content from Google Cloud Storage.

    Args:
        gcs_path: Path within the GCS bucket (e.g. 'specs/product_x.json').

    Returns:
        The file content as a string, or an error message if not found.
    """
    try:
        return read(gcs_path)
    except Exception as exc:
        return f"ERROR reading gs://{gcs_path}: {exc}"


_CONTENT_TYPE_BY_EXTENSION = {
    ".md": "text/markdown",
    ".json": "application/json",
    ".txt": "text/plain",
}


@traced_tool
def gcs_write(gcs_path: str, content: str) -> str:
    """
    Write text content to Google Cloud Storage.

    Args:
        gcs_path: Destination path within the GCS bucket. The content type is
                  inferred from the file extension (.md -> text/markdown,
                  .json -> application/json, else application/json).
        content:  Text content to upload.

    Returns:
        The gs:// URI of the uploaded file.
    """
    ext = "." + gcs_path.rsplit(".", 1)[-1] if "." in gcs_path.rsplit("/", 1)[-1] else ""
    content_type = _CONTENT_TYPE_BY_EXTENSION.get(ext, "application/json")
    return write(gcs_path, content, content_type=content_type)


def gcs_list(prefix: str) -> list[str]:
    """
    List all files under a GCS prefix.

    Args:
        prefix: GCS path prefix (e.g. 'reports/').

    Returns:
        List of blob names.
    """
    return list_prefix(prefix)
