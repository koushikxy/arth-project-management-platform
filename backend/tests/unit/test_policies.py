from datetime import date
from types import SimpleNamespace

import pytest

from app.authorization.conditions import CONDITIONS
from app.authorization.engine import PolicyEngine, engine
from app.core.exceptions import BusinessRuleError, PermissionDenied

OWNER, MEMBER, OUTSIDER, ASSIGNEE = 1, 2, 3, 4


def user(uid):
    return SimpleNamespace(id=uid)


def project():
    members = [SimpleNamespace(user_id=u) for u in (OWNER, MEMBER, ASSIGNEE)]
    return SimpleNamespace(owner_id=OWNER, members=members)


def task(**overrides):
    values = {
        "project": project(),
        "created_by": MEMBER,
        "assignee_id": ASSIGNEE,
        "status": "todo",
        "title": "Write release notes",
        "description": "Cover the new board view",
        "due_date": date(2030, 1, 1),
        "priority": "high",
    }
    return SimpleNamespace(**(values | overrides))


SCENARIOS = [
    ("project member views project", MEMBER, "project:view", project(), True),
    ("non-member views project", OUTSIDER, "project:view", project(), False),
    ("owner updates project", OWNER, "project:update", project(), True),
    ("member updates project", MEMBER, "project:update", project(), False),
    ("owner deletes project", OWNER, "project:delete", project(), True),
    ("non-owner deletes project", MEMBER, "project:delete", project(), False),
    ("member creates task", MEMBER, "task:create", project(), True),
    ("non-member creates task", OUTSIDER, "task:create", project(), False),
    ("creator updates task", MEMBER, "task:update", task(), True),
    ("assignee updates task", ASSIGNEE, "task:update", task(), True),
    ("unrelated member updates task", OWNER, "task:update", task(), False),
    ("outsider updates task", OUTSIDER, "task:update", task(), False),
    ("owner deletes todo task", OWNER, "task:delete", task(), True),
    ("owner deletes in-progress task", OWNER, "task:delete", task(status="in_progress"), False),
    ("owner deletes completed task", OWNER, "task:delete", task(status="completed"), False),
    ("non-owner deletes todo task", MEMBER, "task:delete", task(), False),
    ("complete with everything filled", ASSIGNEE, "task:complete", task(), True),
    ("complete without assignee", MEMBER, "task:complete", task(assignee_id=None), False),
    ("complete without description", ASSIGNEE, "task:complete", task(description="  "), False),
    ("complete without due date", ASSIGNEE, "task:complete", task(due_date=None), False),
    ("member views task", MEMBER, "task:view", task(), True),
    ("outsider views task", OUTSIDER, "task:view", task(), False),
    ("owner manages members", OWNER, "project:manage_members", project(), True),
    ("member manages members", MEMBER, "project:manage_members", project(), False),
]


@pytest.mark.parametrize(
    "uid,action,resource,expected", [s[1:] for s in SCENARIOS], ids=[s[0] for s in SCENARIOS]
)
def test_policy(uid, action, resource, expected):
    assert engine.can(user(uid), action, resource) is expected


def test_unknown_action_is_denied():
    decision = engine.evaluate(user(OWNER), "project:archive", project())
    assert decision.allowed is False


def test_denied_action_raises_403_with_message():
    with pytest.raises(PermissionDenied) as exc:
        engine.authorize(user(MEMBER), "project:delete", project())
    assert exc.value.status_code == 403
    assert "owner" in exc.value.message


def test_completion_lists_every_missing_item():
    with pytest.raises(BusinessRuleError) as exc:
        engine.authorize(user(MEMBER), "task:complete", task(assignee_id=None, description=None))
    assert exc.value.status_code == 422
    assert len(exc.value.details) == 2


def test_rules_come_from_config():
    policies = {"actions": {"project:view": {"rule": "is_owner"}}}
    custom = PolicyEngine(policies, CONDITIONS)
    assert custom.can(user(MEMBER), "project:view", project()) is False
    assert custom.can(user(OWNER), "project:view", project()) is True


def test_unknown_condition_fails_at_load():
    with pytest.raises(ValueError):
        PolicyEngine({"actions": {"x": {"rule": "is_admin"}}}, CONDITIONS)


def test_bad_operator_fails_at_load():
    with pytest.raises(ValueError):
        PolicyEngine({"actions": {"x": {"rule": {"none": ["is_owner"]}}}}, CONDITIONS)


def test_no_role_based_checks():
    assert not any("role" in name or "admin" in name for name in CONDITIONS)


def test_empty_rule_list_is_rejected():
    with pytest.raises(ValueError):
        PolicyEngine({"actions": {"x": {"rule": {"all": []}}}}, CONDITIONS)
