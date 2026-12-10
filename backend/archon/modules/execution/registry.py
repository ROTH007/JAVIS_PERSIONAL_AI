"""Tool registry. Execution itself is not implemented."""

from archon.core.contracts.tools import ActionProposal, ExecutionResult, Tool


class ToolRegistry:
    """Known tools. A proposal naming an unregistered tool is invalid."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool '{tool.name}' is already registered")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def execute(self, proposal: ActionProposal) -> ExecutionResult:
        """Deliberately unimplemented until modules/control can approve actions."""
        raise NotImplementedError
