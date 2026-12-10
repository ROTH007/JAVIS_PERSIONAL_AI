"""Planning. Not implemented yet."""

from archon.core.contracts.tools import ActionProposal


class Planner:
    """Turns a goal into action proposals; never executes them."""

    def plan(self, goal: str) -> list[ActionProposal]:
        raise NotImplementedError
