"""Spot requests that need a tool before the model answers.

Keyword rules: instant and predictable. A model-based router can replace this later.
"""

import re
from typing import Literal

Intent = Literal["health_check", "chat"]

MAX_REQUEST_LENGTH = 300  # longer messages are usually pasted material, not a request
_DEVICE = r"(?:laptop|pc|computer|machine|notebook)\b(?!\s+(?:science|program|code))"
_OWN = r"(?:my|this|the)"
_SYMPTOM = r"(?:slow|slower|lagging|laggy|freezing|frozen|hanging|hot|overheating|loud|sluggish)"
_PART = r"(?:battery|disk space|disk|storage|hard drive|ssd|ram|memory|cpu|processor|temperature)"
_STORE = r"(?:battery|disk|storage|hard drive|ssd)"

_HEALTH_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        rf"\b(?:check|diagnose|scan|inspect)\b(?:\s+up)?(?:\s+on)?\s+{_OWN}\s+{_DEVICE}",
        rf"\bmy\s+{_DEVICE}(?:'s)?(?:\s+\w+){{0,3}}?\s+{_SYMPTOM}\b",
        rf"\bwhy\s+is\s+{_OWN}\s+{_DEVICE}.*\b{_SYMPTOM}\b",
        rf"\b(?:is|how is|how's)\s+{_OWN}\s+{_DEVICE}\s+(?:ok|okay|healthy|fine|alright|doing)\b",
        r"\b(?:system|laptop|pc|computer)\s+health\b",
        rf"\bhealth\s*check\b.*\b{_DEVICE}",
        rf"\b(?:check|show)\s+(?:my|the)\s+{_PART}\b(?!\s+(?:code|leak|usage in))",
        rf"\bmy\s+{_STORE}(?:'s)?\s+health\b",
        rf"\bis\s+my\s+{_STORE}\s+(?:ok|okay|healthy|full|dying)\b",
        r"\bhow much\s+(?:disk space|storage|ram|memory|battery)\b.*\b(?:left|free|do i have)\b",
    )
)


class IntentService:
    """Decides what kind of request this is."""

    def classify(self, text: str) -> Intent:
        if len(text) <= MAX_REQUEST_LENGTH and any(p.search(text) for p in _HEALTH_PATTERNS):
            return "health_check"
        return "chat"
