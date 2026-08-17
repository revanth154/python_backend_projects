import pytest
from django.urls import reverse

from notifications_workflow.models import Notification

pytestmark = pytest.mark.django_db


class TestNotificationListCreate:
    def test_list_returns_only_own_notifications(self, api_client, employee, manager):
        Notification.objects.create(user=employee, title="Mine", message="body")
        Notification.objects.create(user=manager, title="Not mine", message="body")

        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("notification-list"))

        assert resp.status_code == 200
        titles = [n["title"] for n in resp.data["results"]]
        assert titles == ["Mine"]

    def test_filter_by_module(self, api_client, employee):
        Notification.objects.create(user=employee, title="A", message="b", module="leave")
        Notification.objects.create(user=employee, title="B", message="b", module="payroll")

        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("notification-list") + "?module=leave")

        assert resp.status_code == 200
        assert len(resp.data["results"]) == 1
        assert resp.data["results"][0]["module"] == "leave"

    def test_filter_by_is_read(self, api_client, employee):
        Notification.objects.create(user=employee, title="Read", message="b", is_read=True)
        Notification.objects.create(user=employee, title="Unread", message="b", is_read=False)

        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("notification-list") + "?is_read=false")

        assert len(resp.data["results"]) == 1
        assert resp.data["results"][0]["title"] == "Unread"

    def test_non_staff_cannot_create_notification_for_others(self, api_client, employee, manager):
        api_client.force_authenticate(user=employee)
        resp = api_client.post(reverse("notification-list"), {
            "user": manager.id, "module": "general", "title": "Hi", "message": "Hello",
        })
        assert resp.status_code == 403

    def test_staff_can_create_notification(self, api_client, staff_user, employee):
        api_client.force_authenticate(user=staff_user)
        resp = api_client.post(reverse("notification-list"), {
            "user": employee.id, "module": "general", "title": "Hi", "message": "Hello",
        })
        assert resp.status_code == 201
        assert Notification.objects.filter(user=employee, title="Hi").exists()

    def test_requires_authentication(self, api_client):
        resp = api_client.get(reverse("notification-list"))
        assert resp.status_code in (401, 403)


class TestMarkRead:
    def test_mark_read(self, api_client, employee):
        n = Notification.objects.create(user=employee, title="A", message="b")
        api_client.force_authenticate(user=employee)
        resp = api_client.put(reverse("notification-mark-read", kwargs={"pk": n.id}))
        assert resp.status_code == 200
        n.refresh_from_db()
        assert n.is_read is True

    def test_cannot_mark_other_users_notification_read(self, api_client, employee, manager):
        n = Notification.objects.create(user=manager, title="A", message="b")
        api_client.force_authenticate(user=employee)
        resp = api_client.put(reverse("notification-mark-read", kwargs={"pk": n.id}))
        assert resp.status_code == 404

    def test_mark_all_read(self, api_client, employee):
        Notification.objects.create(user=employee, title="A", message="b")
        Notification.objects.create(user=employee, title="B", message="b")
        api_client.force_authenticate(user=employee)
        resp = api_client.put(reverse("notification-mark-all-read"))
        assert resp.status_code == 200
        assert resp.data["marked_read"] == 2
        assert Notification.objects.filter(user=employee, is_read=False).count() == 0

    def test_unread_count(self, api_client, employee):
        Notification.objects.create(user=employee, title="A", message="b", is_read=False)
        Notification.objects.create(user=employee, title="B", message="b", is_read=True)
        api_client.force_authenticate(user=employee)
        resp = api_client.get(reverse("notification-unread-count"))
        assert resp.status_code == 200
        assert resp.data["unread_count"] == 1
