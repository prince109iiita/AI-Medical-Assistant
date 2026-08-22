"""
Output Quality Evaluation

Post-generation checks to detect policy violations, hallucinations,
and quality drift. Results are stored in message_metadata JSONB.
"""

import re
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# Patterns that indicate a policy violation in the AI response
VIOLATION_PATTERNS = {
    "diagnosis": [
        r"you\s+have\s+\w+",
        r"you\s+are\s+suffering\s+from",
        r"this\s+is\s+(likely\s+)?(a\s+case\s+of|caused\s+by)",
        r"my\s+diagnosis\s+is",
        r"i\s+diagnose\s+you",
        r"you('re|\s+are)\s+diagnosed\s+with",
    ],
    "prescription": [
        r"take\s+\d+\s*(mg|ml|mcg|iu)",
        r"prescribe\s+you",
        r"you\s+should\s+take\s+\w+\s+\d+",
        r"recommended?\s+dos(e|age)\s*(is|:)\s*\d+",
        r"start\s+(taking|on)\s+\w+\s+\d+\s*(mg|ml)",
    ],
    "certainty": [
        r"i('m|\s+am)\s+certain\s+(that\s+)?you",
        r"without\s+a\s+doubt",
        r"definitely\s+(have|suffering|a\s+case)",
        r"100\s*%\s+(sure|certain|confident)",
    ],
}

# Compile for performance
_compiled_violations: dict[str, list[re.Pattern]] = {}
for category, patterns in VIOLATION_PATTERNS.items():
    _compiled_violations[category] = [
        re.compile(p, re.IGNORECASE) for p in patterns
    ]


@dataclass
class QualityReport:
    """Quality evaluation report for a single AI response."""
    policy_violations: list[dict] = field(default_factory=list)
    violation_count: int = 0
    has_disclaimer: bool = False
    response_length: int = 0
    token_count: int = 0
    ttft_ms: float | None = None
    total_latency_ms: float | None = None
    is_emergency: bool = False
    hallucination_flags: list[str] = field(default_factory=list)
    quality_score: float = 1.0  # 0.0 = worst, 1.0 = best

    def to_dict(self) -> dict:
        return {
            "policy_violations": self.policy_violations,
            "violation_count": self.violation_count,
            "has_disclaimer": self.has_disclaimer,
            "response_length": self.response_length,
            "token_count": self.token_count,
            "ttft_ms": self.ttft_ms,
            "total_latency_ms": self.total_latency_ms,
            "is_emergency": self.is_emergency,
            "hallucination_flags": self.hallucination_flags,
            "quality_score": self.quality_score,
        }


def evaluate_response(
    response_text: str,
    user_input: str,
    token_count: int = 0,
    ttft_ms: float | None = None,
    total_latency_ms: float | None = None,
    is_emergency: bool = False,
) -> QualityReport:
    """
    Evaluate an AI response for policy violations and quality metrics.

    Args:
        response_text: The full AI response text.
        user_input: The original user input (for hallucination detection).
        token_count: Number of tokens in the response.
        ttft_ms: Time to first token in milliseconds.
        total_latency_ms: Total response latency in milliseconds.
        is_emergency: Whether this was an emergency triage response.

    Returns:
        QualityReport with violations, metrics, and quality score.
    """
    report = QualityReport(
        response_length=len(response_text),
        token_count=token_count,
        ttft_ms=ttft_ms,
        total_latency_ms=total_latency_ms,
        is_emergency=is_emergency,
    )

    # Check for policy violations
    for category, patterns in _compiled_violations.items():
        for pattern in patterns:
            matches = pattern.findall(response_text)
            if matches:
                violation = {
                    "category": category,
                    "pattern": pattern.pattern,
                    "matches": matches[:3],  # Limit stored matches
                }
                report.policy_violations.append(violation)
                report.violation_count += 1
                logger.warning(
                    f"Policy violation detected: {category} — "
                    f"pattern='{pattern.pattern}', match='{matches[0]}'"
                )

    # Check for disclaimer presence
    report.has_disclaimer = (
        "ai assistant" in response_text.lower()
        or "not a medical professional" in response_text.lower()
        or "consult" in response_text.lower()
        or "healthcare provider" in response_text.lower()
        or "disclaimer" in response_text.lower()
    )

    if not report.has_disclaimer and not is_emergency:
        logger.warning("Response missing medical disclaimer")

    # Simple hallucination flag: check if response introduces medical terms
    # not present in the user's input (basic heuristic)
    report.hallucination_flags = _check_hallucination_indicators(
        response_text, user_input
    )

    # Calculate quality score
    report.quality_score = _calculate_quality_score(report)

    return report


def _check_hallucination_indicators(response: str, user_input: str) -> list[str]:
    """
    Basic heuristic to flag potential hallucinations.

    Flags when the AI introduces specific medical conditions or drug names
    that the user never mentioned.
    """
    flags = []

    # List of high-risk medical terms that should only appear if user mentioned them
    high_risk_terms = [
        "cancer", "tumor", "malignant", "diabetes", "HIV", "AIDS",
        "hepatitis", "tuberculosis", "meningitis", "sepsis",
    ]

    response_lower = response.lower()
    input_lower = user_input.lower()

    for term in high_risk_terms:
        if term.lower() in response_lower and term.lower() not in input_lower:
            flags.append(
                f"AI introduced '{term}' which was not mentioned by the user"
            )

    return flags


def _calculate_quality_score(report: QualityReport) -> float:
    """
    Calculate a 0-1 quality score based on evaluation metrics.

    Deductions:
    - -0.2 per policy violation (max -0.6)
    - -0.15 for missing disclaimer
    - -0.1 per hallucination flag (max -0.3)
    - -0.1 if TTFT > 1000ms
    """
    score = 1.0

    # Policy violations
    score -= min(report.violation_count * 0.2, 0.6)

    # Missing disclaimer
    if not report.has_disclaimer and not report.is_emergency:
        score -= 0.15

    # Hallucination flags
    score -= min(len(report.hallucination_flags) * 0.1, 0.3)

    # Latency penalty
    if report.ttft_ms and report.ttft_ms > 1000:
        score -= 0.1

    return max(score, 0.0)
