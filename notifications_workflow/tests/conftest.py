import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient

from notifications_workflow.models import ApprovalStep, ApprovalWorkflow, ModuleChoices

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def employee(db):
    return User.objects.create_user(username="employee", password="pass1234")


@pytest.fixture
def manager(db):
    return User.objects.create_user(username="manager", password="pass1234")


@pytest.fixture
def hr_head(db):
    return User.objects.create_user(username="hr_head", password="pass1234")


@pytest.fixture
def staff_user(db):
    return User.objects.create_user(username="staff", password="pass1234", is_staff=True)


@pytest.fixture
def manager_group(db, manager):
    group = Group.objects.create(name="Manager")
    manager.groups.add(group)
    return group


@pytest.fixture
def hr_group(db, hr_head):
    group = Group.objects.create(name="HR")
    hr_head.groups.add(group)
    return group


@pytest.fixture
def leave_workflow(db, manager_group, hr_group):
    workflow = ApprovalWorkflow.objects.create(
        name="Leave Approval", module=ModuleChoices.LEAVE, is_active=True
    )
    ApprovalStep.objects.create(
        workflow=workflow, step_order=1, step_name="Manager Approval", approver_role=manager_group
    )
    ApprovalStep.objects.create(
        workflow=workflow, step_order=2, step_name="HR Approval", approver_role=hr_group
    )
    return workflow


def auth(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client
