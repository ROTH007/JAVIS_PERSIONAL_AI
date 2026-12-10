"""The clock tool: the model has no clock, so the app reads this computer's. Read-only."""

from datetime import datetime, timedelta
from typing import Any

from archon.core.contracts.tools import Tool

CLOCK_TOOL = Tool(
    name="get_current_time",
    description="Get the current local date, time and weekday from the user's computer.",
    risk_tier=0,
    params_schema={"type": "object", "properties": {}},
)


def tool_schema(tool: Tool) -> dict[str, Any]:
    """The function-calling format model providers expect."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.params_schema,
        },
    }


def _date(moment: datetime) -> str:
    return f"{moment:%A} {moment.day} {moment:%B %Y}"


def describe_now(now: datetime) -> str:
    """The tool's result, as a note for the model. `now` must be timezone-aware."""
    offset = f"{now:%z}"
    # Worked out here because small models get this subtraction wrong.
    left = 24 * 60 - (now.hour * 60 + now.minute)
    return (
        "You have just read this computer's clock. "
        f"Current local time: {now:%H:%M} ({now:%I:%M %p}), UTC{offset[:3]}:{offset[3:]}. "
        f"Today is {_date(now)}. Tomorrow is {_date(now + timedelta(days=1))}. "
        f"Yesterday was {_date(now - timedelta(days=1))}. "
        f"Time until midnight: {left // 60} h {left % 60} min ({left} minutes). "
        "Answer from these values and never say you lack access to a clock."
    )
