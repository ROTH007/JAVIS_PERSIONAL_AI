"""Spot requests that need a tool before the model answers.

Keyword rules: instant and predictable. A model-based router can replace this later.
"""

import re
from typing import Literal

Intent = Literal["health_check", "weather", "time", "chat"]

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


_WHEN = r"(?:today|tonight|tomorrow|now|right now|outside|this week(?:end)?|later)"
# Weather leaves the machine (to a weather service), so these only match real requests for it.
_WEATHER_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\b(?:what|how)(?:'s| is|s)?\s+(?:the\s+)?(?:current\s+)?weather\b",
        r"\b(?:check|show|tell me|get)\s+(?:me\s+)?(?:the\s+|today's\s+)?weather\b",
        rf"\bweather\s+(?:like\b|forecast\b|report\b|{_WHEN}|in\s+(?-i:[A-Z]))",
        r"^\W*(?:the\s+|today's\s+|current\s+)?weather\W*(?:please\W*)?$",
        r"\bis\s+it\s+(?:raining|going to rain|sunny|cloudy|windy)\b",
        rf"\bis\s+it\s+(?:hot|cold|warm)\s+{_WHEN}",
        r"\bwill\s+it\s+rain\b",
        r"\bdo\s+i\s+need\s+(?:an\s+)?umbrella\b",
        rf"\bhow\s+(?:hot|cold|warm)\s+is\s+it\b(?:\s+{_WHEN}|\W*$)",
        r"\b(?:temperature|humidity)\s+outside\b",
    )
)
_TIME_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\bwhat(?:'s|s| is)?\s+(?:the\s+)?(?:current\s+|local\s+)?time\b"
        r"(?!\s+(?:complexity|zone|does|did|do|should|would|will|to)\b)",
        r"\b(?:tell me|give me|got)\s+the\s+time\b",
        r"\b(?:current|local)\s+(?:time|date)\b",
        r"\bwhat(?:'s|s| is)?\s+(?:the\s+|today's\s+)date\b(?!\s+(?:of|for|format)\b)",
        r"\btoday's\s+date\b",
        r"\bwhat\s+(?:day|date|month|year)\s+(?:is\s+(?:it|today|tomorrow)|was\s+yesterday)\b",
        r"\bwhat(?:'s|s| is)?\s+(?:today|tomorrow)\W*$",
    )
)


# Loose on purpose: it only decides whether the model is offered the clock tool.
_ABOUT_TIME = re.compile(
    r"\b(?:time|date|day|days|today|tonight|tomorrow|yesterday|week|weekend|month|year|hour|hours|"
    r"minute|minutes|noon|midnight|o'clock|clock|late|early|ago|until|till|how long|when|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|christmas|new year|birthday)\b",
    re.IGNORECASE,
)


class IntentService:
    """Decides what kind of request this is."""

    def classify(self, text: str) -> Intent:
        if len(text) > MAX_REQUEST_LENGTH:
            return "chat"
        kinds: tuple[tuple[Intent, tuple[re.Pattern[str], ...]], ...] = (
            ("health_check", _HEALTH_PATTERNS),
            ("weather", _WEATHER_PATTERNS),
            ("time", _TIME_PATTERNS),
        )
        for intent, patterns in kinds:
            if any(p.search(text) for p in patterns):
                return intent
        return "chat"

    def mentions_time(self, text: str) -> bool:
        """Might answering this need the clock?"""
        return bool(_ABOUT_TIME.search(text))
