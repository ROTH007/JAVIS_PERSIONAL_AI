"""ArchonPipeline: the one orchestrator. Modules never call each other sideways.

Stages: intent -> context -> plan -> control -> execute -> verify -> memory.
Phase 1 implements only the chat path through the ProviderManager; every other stage is a
pass-through stub that records itself in the trace so the UI can show pipeline steps.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field

from archon.core.contracts.llm import LLMResult, Message
from archon.core.events import EventBus
from archon.modules.ai_providers import ProviderManager

SYSTEM_PROMPT = (
    "You are ARCHON, a local-first personal assistant. Be concise and helpful. "
    "You may propose actions but you never execute them yourself."
)

STAGES = ("intent", "context", "plan", "control", "execute", "verify", "memory")


@dataclass
class PipelineRun:
    task_id: str
    task_type: str
    messages: list[Message]
    trace: list[str] = field(default_factory=list)
    result: LLMResult | None = None


class ArchonPipeline:
    def __init__(self, providers: ProviderManager, events: EventBus | None = None) -> None:
        self.providers = providers
        self.events = events or EventBus()
        self._runs: dict[str, PipelineRun] = {}

    def start(self, text: str, *, task_type: str = "chat") -> PipelineRun:
        if task_type not in self.providers.routes():
            raise KeyError(task_type)
        run = PipelineRun(
            task_id=str(uuid.uuid4()),
            task_type=self._recognize_intent(text, task_type),
            messages=[
                Message(role="system", content=SYSTEM_PROMPT),
                Message(role="user", content=text),
            ],
        )
        run.trace.append("intent")
        self._build_context(run)
        self._runs[run.task_id] = run
        return run

    def get(self, task_id: str) -> PipelineRun | None:
        return self._runs.get(task_id)

    def complete(self, run: PipelineRun) -> LLMResult:
        """Non-streaming answer for a run."""
        run.result = self.providers.chat(run.task_type, run.messages)
        self._finish(run)
        return run.result

    def stream(self, run: PipelineRun) -> Iterator[str]:
        yield from self.providers.stream(run.task_type, run.messages)
        self._finish(run)

    # --- stage stubs -------------------------------------------------------------------------

    def _recognize_intent(self, text: str, default: str) -> str:
        # TODO(phase-2): rule-based intent first, small local model as fallback.
        return default

    def _build_context(self, run: PipelineRun) -> None:
        # TODO(phase-3): add trusted knowledge + recent memory, each labelled with its source.
        run.trace.append("context")

    def _finish(self, run: PipelineRun) -> None:
        # TODO(phase-4): plan -> control (rules, permissions, approval) -> execute -> verify.
        run.trace.extend(["plan", "control", "execute", "verify"])
        # TODO(phase-3): memory update via the event bus.
        run.trace.append("memory")
        self.events.publish("TaskCompleted", {"task_id": run.task_id})
