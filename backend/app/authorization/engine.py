import json
from dataclasses import dataclass
from pathlib import Path

from app.authorization.conditions import CONDITIONS
from app.core.exceptions import BusinessRuleError, PermissionDenied

POLICY_FILE = Path(__file__).with_name("policies.json")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    failed: tuple[str, ...] = ()


class PolicyEngine:
    def __init__(self, policies: dict, conditions: dict):
        self.actions = policies["actions"]
        self.hints = policies.get("conditions", {})
        self.conditions = conditions
        for name, policy in self.actions.items():
            self._check(name, policy["rule"])

    @classmethod
    def from_file(cls, path: Path = POLICY_FILE, conditions: dict = CONDITIONS):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f), conditions)

    def _check(self, action: str, rule) -> None:
        if isinstance(rule, str):
            if rule not in self.conditions:
                raise ValueError(f"Policy {action} uses unknown condition {rule}")
            return
        if not isinstance(rule, dict) or len(rule) != 1 or next(iter(rule)) not in ("all", "any"):
            raise ValueError(f"Policy {action} has an invalid rule: {rule}")
        items = next(iter(rule.values()))
        if not isinstance(items, list) or not items:
            raise ValueError(f"Policy {action} has an empty rule list")
        for item in items:
            self._check(action, item)

    def _evaluate(self, rule, user, resource) -> Decision:
        if isinstance(rule, str):
            allowed = bool(self.conditions[rule](user, resource))
            return Decision(allowed, () if allowed else (rule,))
        operator, items = next(iter(rule.items()))
        results = [self._evaluate(item, user, resource) for item in items]
        failed = tuple(f for r in results for f in r.failed)
        if operator == "all":
            return Decision(not failed, failed)
        allowed = any(r.allowed for r in results)
        return Decision(allowed, () if allowed else failed)

    def evaluate(self, user, action: str, resource) -> Decision:
        policy = self.actions.get(action)
        if policy is None:
            return Decision(False, ("unknown_action",))
        return self._evaluate(policy["rule"], user, resource)

    def can(self, user, action: str, resource) -> bool:
        return self.evaluate(user, action, resource).allowed

    def authorize(self, user, action: str, resource) -> None:
        decision = self.evaluate(user, action, resource)
        if decision.allowed:
            return
        policy = self.actions.get(action, {})
        message = policy.get("message", "You are not allowed to do this")
        details = [self.hints[f] for f in decision.failed if f in self.hints]
        error = BusinessRuleError if policy.get("status") == 422 else PermissionDenied
        raise error(message, details)


engine = PolicyEngine.from_file()
authorize = engine.authorize
can = engine.can
