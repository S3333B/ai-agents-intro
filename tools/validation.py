"""Deterministic structural validation for generated study guides."""

import re
from typing import TypedDict

REQUIRED_SECTIONS = [
    "Topic",
    "Simple Explanation",
    "Key Concepts",
    "Example",
    "Practice Exercise",
    "Common Mistakes",
    "Review Comments",
    "Final Summary",
]

HEADING_PATTERN = re.compile(
    r"^#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$",
    flags=re.MULTILINE,
)


class ValidationResult(TypedDict):
    """Result returned by :func:`validate_required_sections`."""

    valid: bool
    missing_sections: list[str]


def validate_required_sections(markdown: str) -> ValidationResult:
    """Check that every required study-guide heading exists.

    Validation is intentionally structural: section contents are not judged.
    Headings must use the exact expected spelling and Markdown heading syntax,
    but any heading level from one through six is accepted.

    Args:
        markdown: Markdown study-guide content to inspect.

    Returns:
        A dictionary containing ``valid`` and ``missing_sections``.
    """
    headings = {heading.strip() for heading in HEADING_PATTERN.findall(markdown)}
    missing_sections = [
        section for section in REQUIRED_SECTIONS if section not in headings
    ]

    return {
        "valid": not missing_sections,
        "missing_sections": missing_sections,
    }
