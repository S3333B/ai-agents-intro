"""Deterministic file-writing tool for generated study guides."""

from pathlib import Path

ERROR_PREFIX = "Error saving Markdown file"


def save_markdown_file(file_path: str, content: str) -> str:
    """Write Markdown content to a UTF-8 file and return a useful status.

    The destination's parent directories are created automatically. Expected
    path and file-system errors are returned as readable messages so callers
    can report them without exposing a traceback.

    Args:
        file_path: Destination path for the Markdown file.
        content: Markdown text to write.

    Returns:
        A success message containing the absolute saved path, or an error
        message beginning with ``Error saving Markdown file``.
    """
    try:
        path = Path(file_path).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    except (OSError, TypeError, ValueError) as error:
        return f"{ERROR_PREFIX} to {file_path!r}: {error}"

    return f"Markdown saved to: {path.resolve()}"
