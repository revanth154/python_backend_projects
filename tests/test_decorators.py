import pytest

from hrms.decorators import (
    BusinessRuleViolation,
    PermissionDenied,
    audit_action,
    require_permission,
    timed_execution,
    validate_business_rules,
)


class FakeUser:
    def __init__(self, perms, authenticated=True):
        self._perms = set(perms)
        self.is_authenticated = authenticated
        self.id = 99

    def has_perm(self, perm):
        return perm in self._perms


def test_require_permission_allows_authorized_user():
    user = FakeUser(perms={"leave.approve"})

    @require_permission("leave.approve")
    def approve(user=None):
        return "approved"

    assert approve(user=user) == "approved"


def test_require_permission_denies_missing_permission():
    user = FakeUser(perms=set())

    @require_permission("leave.approve")
    def approve(user=None):
        return "approved"

    with pytest.raises(PermissionDenied):
        approve(user=user)


def test_require_permission_denies_unauthenticated():
    user = FakeUser(perms={"leave.approve"}, authenticated=False)

    @require_permission("leave.approve")
    def approve(user=None):
        return "approved"

    with pytest.raises(PermissionDenied):
        approve(user=user)


def test_audit_action_logs_success_and_returns_value(caplog):
    @audit_action("TEST_ACTION")
    def do_something(x):
        return x * 2

    with caplog.at_level("INFO"):
        assert do_something(21) == 42
    assert any("AUDIT_SUCCESS" in r.message for r in caplog.records)


def test_audit_action_logs_failure_and_reraises(caplog):
    @audit_action("TEST_ACTION")
    def do_something_bad():
        raise ValueError("boom")

    with caplog.at_level("WARNING"):
        with pytest.raises(ValueError):
            do_something_bad()
    assert any("AUDIT_FAILURE" in r.message for r in caplog.records)


def test_timed_execution_preserves_return_value():
    @timed_execution
    def add(a, b):
        return a + b

    assert add(2, 3) == 5


def test_validate_business_rules_passes_when_no_violations():
    def rule_ok(x, **_):
        return None

    @validate_business_rules(rule_ok)
    def do_thing(x):
        return x

    assert do_thing(5) == 5


def test_validate_business_rules_raises_on_violation():
    def rule_fails(x, **_):
        return "x must be positive" if x < 0 else None

    @validate_business_rules(rule_fails)
    def do_thing(x):
        return x

    with pytest.raises(BusinessRuleViolation):
        do_thing(-1)


def test_decorators_preserve_function_metadata():
    @audit_action("X")
    @timed_execution
    def documented_func():
        """A docstring that should survive decoration."""
        return 1

    assert documented_func.__name__ == "documented_func"
    assert "docstring" in documented_func.__doc__
