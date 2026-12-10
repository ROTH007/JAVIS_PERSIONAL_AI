"""Choose how much of a transcript to send with the next request."""

from archon.core.contracts.llm import Message

# Leaves room in an 8192-token window for the system prompt, a long question and the reply.
DEFAULT_TOKEN_BUDGET = 4000


def estimate_tokens(text: str) -> int:
    """Deliberately generous: bytes/3 also holds up for non-Latin scripts such as Khmer."""
    return len(text.encode("utf-8")) // 3 + 4


def recent_history(messages: list[Message], budget: int = DEFAULT_TOKEN_BUDGET) -> list[Message]:
    """The newest whole turns (starting at a user message) that fit in `budget`."""
    used, start = 0, len(messages)
    for index in range(len(messages) - 1, -1, -1):
        used += estimate_tokens(messages[index].content)
        if used > budget:
            break
        if messages[index].role == "user":
            start = index
    return messages[start:]
