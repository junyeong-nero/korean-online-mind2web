from __future__ import annotations

import re


# Korean PII patterns
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email", re.compile(r"[\w.\-+]+@[\w.\-]+\.\w{2,}", re.IGNORECASE)),
    (
        "phone_kr",
        re.compile(
            r"(?:010|011|016|017|018|019)"
            r"[-.\s]?\d{3,4}[-.\s]?\d{4}"
        ),
    ),
    (
        "phone_general",
        re.compile(r"0\d{1,2}[-.\s]\d{3,4}[-.\s]\d{4}"),
    ),
    (
        "resident_id",
        re.compile(r"\d{6}[-\s][1-4]\d{6}"),
    ),
    (
        "credit_card",
        re.compile(r"\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}"),
    ),
    (
        "bank_account",
        re.compile(r"\d{3,6}[-\s]\d{2,6}[-\s]\d{2,6}(?:[-\s]\d{2,3})?"),
    ),
    (
        "passport",
        re.compile(r"[A-Z]{1,2}\d{7,9}", re.IGNORECASE),
    ),
]

_REPLACEMENT_MAP: dict[str, str] = {
    "email": "[EMAIL]",
    "phone_kr": "[PHONE]",
    "phone_general": "[PHONE]",
    "resident_id": "[RESIDENT_ID]",
    "credit_card": "[CARD]",
    "bank_account": "[ACCOUNT]",
    "passport": "[PASSPORT]",
}


class PIIRemover:
    """Applies Korean PII redaction patterns to text."""

    def __init__(self, patterns: list[tuple[str, re.Pattern[str]]] | None = None) -> None:
        self._patterns = patterns or _PATTERNS

    def clean(self, text: str) -> str:
        if not text:
            return text
        result = text
        for name, pattern in self._patterns:
            replacement = _REPLACEMENT_MAP.get(name, "[REDACTED]")
            result = pattern.sub(replacement, result)
        return result

    def has_pii(self, text: str) -> bool:
        if not text:
            return False
        return any(pattern.search(text) for _, pattern in self._patterns)


def remove_pii(text: str) -> str:
    """Convenience wrapper for one-off PII removal."""
    return PIIRemover().clean(text)
