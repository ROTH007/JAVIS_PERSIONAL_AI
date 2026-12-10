"""Rule evaluation. Not implemented yet."""

from archon.core.contracts.tools import ActionProposal


class RuleEngine:
    """Evaluates rules from config/permissions.yaml."""

    def evaluate(self, proposal: ActionProposal) -> str:
        raise NotImplementedError
