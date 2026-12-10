"""Permission decisions. Not implemented yet, so everything is denied."""

from archon.core.contracts.tools import ActionProposal


class PermissionService:
    """Maps risk tiers to allow / ask / ask+reauth / deny. Must fail closed."""

    def decide(self, proposal: ActionProposal) -> str:
        return "deny"
