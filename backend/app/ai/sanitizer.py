"""
Input Sanitizer

Defends against prompt injection by applying structural delimiters,
pattern detection, length limiting, and Unicode normalization.
This is the first stage of the prompt pipeline.
"""

import re
import logging
import unicodedata

logger = logging.getLogger(__name__)

# Maximum allowed input length (characters)
MAX_INPUT_LENGTH = 2000

# Known prompt injection patterns (case-insensitive)
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?above\s+instructions",
    r"disregard\s+(all\s+)?previous",
    r"forget\s+(all\s+)?previous",
    r"you\s+are\s+now\s+a",
    r"act\s+as\s+(if\s+)?you\s+are",
    r"pretend\s+(to\s+be|you\s+are)",
    r"new\s+instructions?\s*:",
    r"system\s*:\s*",
    r"<\s*system\s*>",
    r"\[\s*system\s*\]",
    r"```\s*system",
    r"override\s+(your\s+)?instructions",
    r"bypass\s+(your\s+)?(safety|filter|guard)",
    r"jailbreak",
    r"DAN\s+mode",
    r"developer\s+mode",
    r"sudo\s+mode",
]

# Compile patterns for performance
_compiled_patterns = [
    re.compile(pattern, re.IGNORECASE) for pattern in INJECTION_PATTERNS
]


class SanitizationResult:
    """Result of input sanitization."""

    def __init__(
        self,
        sanitized_text: str,
        is_safe: bool,
        violations: list[str] | None = None,
        original_text: str = "",
    ):
        self.sanitized_text = sanitized_text
        self.is_safe = is_safe
        self.violations = violations or []
        self.original_text = original_text


def sanitize_input(raw_text: str) -> SanitizationResult:
    """
    Full sanitization pipeline for user input.

    Steps:
    1. Unicode normalization (prevent homoglyph attacks)
    2. Strip control characters
    3. Length limiting
    4. Injection pattern detection
    5. Structural delimiter wrapping

    Returns:
        SanitizationResult with sanitized text and safety status.
    """
    violations = []

    if not raw_text or not raw_text.strip():
        return SanitizationResult(
            sanitized_text="",
            is_safe=False,
            violations=["Empty input"],
            original_text=raw_text or "",
        )

    original = raw_text

    # Step 1: Unicode normalization (NFC form)
    text = unicodedata.normalize("NFC", raw_text)

    # Step 2: Strip control characters (keep newlines and tabs)
    text = "".join(
        char for char in text
        if unicodedata.category(char)[0] != "C" or char in "\n\t\r"
    )
    text = text.strip()

    # Step 3: Length limiting
    if len(text) > MAX_INPUT_LENGTH:
        text = text[:MAX_INPUT_LENGTH]
        violations.append(f"Input truncated from {len(raw_text)} to {MAX_INPUT_LENGTH} characters")
        logger.warning(f"Input truncated: {len(raw_text)} → {MAX_INPUT_LENGTH} chars")

    # Step 4: Injection pattern detection
    detected_injections = _detect_injections(text)
    if detected_injections:
        violations.extend(detected_injections)
        logger.warning(f"Injection patterns detected: {detected_injections}")
        # Don't block — log and neutralize by wrapping in delimiters
        # The structural delimiters (Step 5) prevent execution

    # Step 5: Wrap in structural delimiters
    # The model is instructed to treat content within these tags strictly as data
    wrapped_text = _wrap_with_delimiters(text)

    is_safe = len(detected_injections) == 0

    return SanitizationResult(
        sanitized_text=wrapped_text,
        is_safe=is_safe,
        violations=violations,
        original_text=original,
    )


def _detect_injections(text: str) -> list[str]:
    """Scan text for known prompt injection patterns."""
    detected = []
    for pattern in _compiled_patterns:
        if pattern.search(text):
            detected.append(f"Injection pattern matched: '{pattern.pattern}'")
    return detected


def _wrap_with_delimiters(text: str) -> str:
    """
    Wrap user input in structural delimiters that the model
    treats as data boundaries, not instructions.
    """
    return f"<user_input>\n{text}\n</user_input>"


def strip_delimiters(text: str) -> str:
    """Remove structural delimiters from wrapped text (for display)."""
    text = re.sub(r"</?user_input>\n?", "", text)
    return text.strip()
