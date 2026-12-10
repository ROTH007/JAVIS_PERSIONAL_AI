import pytest

from archon.modules.intent.service import IntentService


@pytest.mark.parametrize(
    "text",
    [
        "check my laptop",
        "Check my PC please",
        "can you check up on this computer?",
        "why is my PC slow?",
        "why is my laptop so slow today",
        "My computer has been really laggy",
        "my laptop is getting hot",
        "is my laptop ok?",
        "how's my computer doing",
        "run a system health report",
        "check my battery",
        "show the disk space",
        "is my battery dying",
        "my battery health",
        "how much disk space do I have left?",
    ],
)
def test_health_requests(text: str) -> None:
    assert IntentService().classify(text) == "health_check"


@pytest.mark.parametrize(
    "text",
    [
        "what is 17 times 23?",
        "which laptop should I buy?",
        "check my computer science homework",
        "why is my python code slow?",
        "why is the sky blue",
        "explain how a battery works",
        "check my code for a memory leak",
        "how much memory does an elephant have",
        "write a slow cooker recipe on my laptop",
        "check my laptop " + "x" * 400,
    ],
)
def test_ordinary_chat(text: str) -> None:
    assert IntentService().classify(text) == "chat"
