from unittest.mock import patch
from django.test import TestCase, RequestFactory
from django.http import HttpResponse
from django.views import View
from accounts.models import User
from accounts.decorators import role_required, RoleRequiredMixin

class DummyView(RoleRequiredMixin, View):
    allowed_roles = ['ADMIN']
    def get(self, request):
        return HttpResponse("Success")

class EmployeePermissionsTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.admin_user = User.objects.create_user(
            email="admin@company.local",
            username="admin@company.local",
            employee_id="ADM001",
            role="ADMIN",
            password="testpassword123"
        )
        self.employee_user = User.objects.create_user(
            email="emp@company.local",
            username="emp@company.local",
            employee_id="EMP001",
            role="EMPLOYEE",
            password="testpassword123"
        )

    def test_role_required_decorator_allowed(self):
        @role_required(['ADMIN'])
        def dummy_view(request):
            return HttpResponse("Allowed")

        request = self.factory.get('/dummy/')
        request.user = self.admin_user
        response = dummy_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"Allowed")

    @patch('accounts.decorators.messages')
    def test_role_required_decorator_denied(self, mock_messages):
        @role_required(['ADMIN'])
        def dummy_view(request):
            return HttpResponse("Allowed")

        request = self.factory.get('/dummy/')
        request.user = self.employee_user
        
        response = dummy_view(request)
        self.assertEqual(response.status_code, 302)
        mock_messages.error.assert_called_once()

    def test_role_required_mixin_allowed(self):
        request = self.factory.get('/dummy/')
        request.user = self.admin_user
        
        view = DummyView()
        response = view.dispatch(request)
        self.assertEqual(response.status_code, 200)

