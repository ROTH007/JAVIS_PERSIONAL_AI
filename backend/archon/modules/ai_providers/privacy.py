"""Privacy redactor applied to everything bound for a cloud provider."""

from archon.core.contracts.llm import Message


def redact_for_cloud(messages: list[Message]) -> list[Message]:
    """TODO(phase-2): strip Restricted knowledge and personal Memory before any cloud call.

    Intended behaviour: every context item carries its source and access level; anything
    marked Restricted, and anything originating from personal Memory, is removed (not
    merely masked) before the messages leave this machine. Today this returns the input
    unchanged, so cloud must stay disabled until it is implemented.
    """
    return messages
