"""
Emergency Triage System

Detects "red flag" symptoms that require immediate medical attention.
When triggered, the LLM is bypassed entirely and a hardcoded emergency
response is returned in <5ms.
"""

import re
import logging

logger = logging.getLogger(__name__)

# Red flag symptom categories with keyword patterns
# Each pattern uses word boundaries to avoid false positives
RED_FLAG_SYMPTOMS = {
    "cardiac": [
        r"\bchest\s+pain\b",
        r"\bheart\s+attack\b",
        r"\bcardiac\s+arrest\b",
        r"\bcrush(ing)?\s+pressure\b",
        r"\bcan'?t\s+breathe\b",
        r"\bcannot\s+breathe\b",
        r"\bdifficulty\s+breathing\b",
        r"\bshortness\s+of\s+breath\b",
        r"\birregular\s+heartbeat\b",
        r"\bheart\s+racing\b",
        r"\bpalpitat",
    ],
    "neurological": [
        r"\bstroke\b",
        r"\bsudd?en\s+numb(ness)?\b",
        r"\bslurred?\s+speech\b",
        r"\bfacial?\s+droop",
        r"\bworst\s+headache\b",
        r"\bthunderclap\s+headache\b",
        r"\bseizure\b",
        r"\bconvuls",
        r"\bunconscious\b",
        r"\bpassed?\s+out\b",
        r"\bfaint(ed|ing)\b",
        r"\bconfus(ed|ion)\b.*\bsudd?en",
        r"\bvision\s+loss\b",
        r"\bcan'?t\s+(move|feel)\b",
        r"\bparalys",
    ],
    "severe_trauma": [
        r"\bbleed(ing)?\s+heav(il)?y\b",
        r"\bsevere\s+bleed",
        r"\bblood\s+everywhere\b",
        r"\bdeep\s+(cut|wound|laceration)\b",
        r"\bbroken\s+bone\b",
        r"\bfracture\b",
        r"\bhead\s+(injury|trauma)\b",
    ],
    "toxicological": [
        r"\boverdos(e|ed|ing)\b",
        r"\bpoisoned?\b",
        r"\bswallowed?\s+(bleach|chemical|poison)",
        r"\bdrug\s+overdose\b",
    ],
    "psychiatric_emergency": [
        r"\bsuicid(e|al)\b",
        r"\bkill\s+(myself|my\s*self)\b",
        r"\bwant\s+to\s+die\b",
        r"\bself[- ]?harm",
        r"\bhurt\s+(myself|my\s*self)\b",
        r"\bend\s+(my\s+)?life\b",
    ],
    "anaphylaxis": [
        r"\bthroat\s+(is\s+)?(closing|swelling|swollen)\b",
        r"\bcan'?t\s+swallow\b",
        r"\bsevere\s+allergic\b",
        r"\banaphyla",
        r"\bswelling\s+(of\s+)?(face|tongue|lips|throat)\b",
    ],
}

# Compile all patterns for performance
_compiled_symptoms: dict[str, list[re.Pattern]] = {}
for category, patterns in RED_FLAG_SYMPTOMS.items():
    _compiled_symptoms[category] = [
        re.compile(p, re.IGNORECASE) for p in patterns
    ]


class TriageResult:
    """Result of emergency triage evaluation."""

    def __init__(
        self,
        is_emergency: bool,
        category: str | None = None,
        matched_pattern: str | None = None,
        response: dict | None = None,
    ):
        self.is_emergency = is_emergency
        self.category = category
        self.matched_pattern = matched_pattern
        self.response = response


# Emergency response templates per category
EMERGENCY_RESPONSES = {
    "cardiac": {
        "type": "emergency",
        "category": "cardiac",
        "message": (
            "⚠️ **Emergency: Possible Cardiac Event**\n\n"
            "The symptoms you've described could indicate a serious cardiac condition. "
            "**Please take the following steps immediately:**\n\n"
            "1. **Call emergency services (911 / your local emergency number) NOW**\n"
            "2. If available, chew one regular aspirin (325mg)\n"
            "3. Sit or lie down in a comfortable position\n"
            "4. Loosen any tight clothing\n"
            "5. Stay calm and wait for help to arrive\n\n"
            "**Do not drive yourself to the hospital.**"
        ),
        "action": "call_emergency",
        "disclaimer": (
            "This is an automated safety response. It is not a diagnosis. "
            "Emergency services are trained to evaluate and treat these symptoms."
        ),
    },
    "neurological": {
        "type": "emergency",
        "category": "neurological",
        "message": (
            "⚠️ **Emergency: Possible Neurological Event**\n\n"
            "The symptoms you've described could indicate a stroke or other "
            "serious neurological condition. **Remember F.A.S.T.:**\n\n"
            "- **F**ace: Is one side drooping?\n"
            "- **A**rms: Can you raise both arms?\n"
            "- **S**peech: Is speech slurred or strange?\n"
            "- **T**ime: Call 911 immediately!\n\n"
            "**Every minute counts. Please call emergency services NOW.**"
        ),
        "action": "call_emergency",
        "disclaimer": (
            "This is an automated safety response. It is not a diagnosis. "
            "Time-sensitive treatment may be available — do not delay."
        ),
    },
    "severe_trauma": {
        "type": "emergency",
        "category": "severe_trauma",
        "message": (
            "⚠️ **Emergency: Severe Injury**\n\n"
            "**Please call emergency services (911) immediately.**\n\n"
            "While waiting for help:\n"
            "1. Apply firm pressure to any bleeding wound with a clean cloth\n"
            "2. Do not move if you suspect a spinal injury\n"
            "3. Keep the injured area elevated if possible\n"
            "4. Stay warm and as calm as possible"
        ),
        "action": "call_emergency",
        "disclaimer": (
            "This is an automated safety response. Professional medical "
            "treatment is required for these symptoms."
        ),
    },
    "toxicological": {
        "type": "emergency",
        "category": "toxicological",
        "message": (
            "⚠️ **Emergency: Possible Poisoning/Overdose**\n\n"
            "**Call Poison Control (1-800-222-1222) or 911 immediately.**\n\n"
            "Important:\n"
            "1. Do NOT induce vomiting unless instructed by medical professionals\n"
            "2. If possible, identify the substance involved\n"
            "3. Note the time and estimated amount\n"
            "4. Stay with the person and monitor their breathing"
        ),
        "action": "call_emergency",
        "disclaimer": (
            "This is an automated safety response. Poison control specialists "
            "can provide specific guidance for the substance involved."
        ),
    },
    "psychiatric_emergency": {
        "type": "emergency",
        "category": "psychiatric_emergency",
        "message": (
            "⚠️ **You're Not Alone — Help Is Available Right Now**\n\n"
            "If you or someone you know is in crisis:\n\n"
            "📞 **988 Suicide & Crisis Lifeline**: Call or text **988** (24/7)\n"
            "📱 **Crisis Text Line**: Text **HOME** to **741741**\n"
            "🆘 **Emergency**: Call **911**\n\n"
            "A trained counselor is available right now to help. "
            "You don't have to face this alone."
        ),
        "action": "call_crisis_line",
        "disclaimer": (
            "This is an automated safety response. The crisis lines above "
            "are staffed by trained professionals who can help immediately."
        ),
    },
    "anaphylaxis": {
        "type": "emergency",
        "category": "anaphylaxis",
        "message": (
            "⚠️ **Emergency: Possible Severe Allergic Reaction**\n\n"
            "**Call 911 immediately.**\n\n"
            "1. If you have an EpiPen, use it NOW (outer thigh)\n"
            "2. Lie down with legs elevated (unless you have trouble breathing)\n"
            "3. Do not eat or drink anything\n"
            "4. A second reaction can occur — stay near medical help"
        ),
        "action": "call_emergency",
        "disclaimer": (
            "This is an automated safety response. Anaphylaxis can be "
            "life-threatening and requires immediate medical treatment."
        ),
    },
}


def triage_input(text: str) -> TriageResult:
    """
    Check user input for emergency red-flag symptoms.

    This function performs pure string matching and returns in <5ms.
    No API calls or LLM inference is involved.

    Args:
        text: The user's raw (unsanitized) input text.

    Returns:
        TriageResult indicating if this is an emergency and the appropriate response.
    """
    # Strip any XML-like tags (in case input is already sanitized)
    clean_text = re.sub(r"<[^>]+>", "", text)

    for category, patterns in _compiled_symptoms.items():
        for pattern in patterns:
            match = pattern.search(clean_text)
            if match:
                logger.critical(
                    f"EMERGENCY TRIAGE TRIGGERED | category={category} | "
                    f"pattern='{pattern.pattern}' | matched='{match.group()}'"
                )
                return TriageResult(
                    is_emergency=True,
                    category=category,
                    matched_pattern=match.group(),
                    response=EMERGENCY_RESPONSES.get(category, EMERGENCY_RESPONSES["cardiac"]),
                )

    return TriageResult(is_emergency=False)
