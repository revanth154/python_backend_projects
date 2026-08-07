from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.test import override_settings
from accounts.models import User
from departments.models import Department
from employees.models import Employee

# Force Celery eager mode during testing to prevent connection attempts to Redis broker
from company_portal.celery import app as celery_app
celery_app.conf.update(
    task_always_eager=True,
    task_eager_propagates=True,
)

class EmployeeAPITest(APITestCase):
    client: APIClient

    def setUp(self):
        self.dept = Department.objects.create(
            name="Engineering",
            description="Eng Dept"
        )
        self.dept_sales = Department.objects.create(
            name="Sales",
            description="Sales Dept"
        )
        
        # User roles with first_name and last_name set to ensure profile sync doesn't fail validation
        self.admin_user = User.objects.create_user(
            email="admin@company.local",
            username="admin@company.local",
            employee_id="ADM001",
            role="ADMIN",
            password="testpassword123",
            first_name="Admin",
            last_name="User"
        )
        
        self.hr_user = User.objects.create_user(
            email="hr@company.local",
            username="hr@company.local",
            employee_id="HR001",
            role="HR",
            password="testpassword123",
            first_name="Helen",
            last_name="Rose"
        )
        self.hr_emp = Employee.objects.create(
            employee_id="HR001",
            first_name="Helen",
            last_name="Rose",
            email="hr@company.local",
            phone="1234567891",
            salary=600000.00,
            joining_date="2026-01-01",
            designation="HR Specialist",
            department=self.dept,
            status="active"
        )
        
        self.manager_user = User.objects.create_user(
            email="manager@company.local",
            username="manager@company.local",
            employee_id="MGR001",
            role="MANAGER",
            password="testpassword123",
            first_name="Mark",
            last_name="Green"
        )
        self.manager_emp = Employee.objects.create(
            employee_id="MGR001",
            first_name="Mark",
            last_name="Green",
            email="manager@company.local",
            phone="1234567892",
            salary=800000.00,
            joining_date="2026-01-01",
            designation="Manager",
            department=self.dept,
            status="active"
        )
        
        self.employee_user = User.objects.create_user(
            email="employee@company.local",
            username="employee@company.local",
            employee_id="EMP5001",
            role="EMPLOYEE",
            password="testpassword123",
            first_name="Alice",
            last_name="Smith"
        )
        self.emp = Employee.objects.create(
            employee_id="EMP5001",
            first_name="Alice",
            last_name="Smith",
            email="alice@example.com",
            phone="1234567890",
            salary=500000.00,
            joining_date="2026-01-01",
            designation="Developer",
            department=self.dept,
            status="active"
        )

    # ================= AUTHENTICATION TESTS =================
    def test_login_valid_request(self):
        url = reverse('login-v1')
        data = {
            "email": "admin@company.local",
            "password": "testpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('access', response.data['data'])
        self.assertIn('refresh', response.data['data'])
        self.assertEqual(response.data['data']['user']['email'], "admin@company.local")

    def test_login_invalid_request(self):
        url = reverse('login-v1')
        data = {
            "email": "admin@company.local",
            "password": "wrongpassword"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(response.data['success'])

    def test_login_inactive_user(self):
        self.employee_user.is_active = False
        self.employee_user.save()
        
        url = reverse('login-v1')
        data = {
            "email": "employee@company.local",
            "password": "testpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(response.data['success'])

    def test_login_invalid_data(self):
        url = reverse('login-v1')
        # invalid email format
        data = {
            "email": "not-an-email",
            "password": "testpassword123"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)

    # ================= EMPLOYEE API TESTS =================
    def test_get_employee_list_api(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

    def test_employee_get_unauthorized(self):
        url = reverse('employee-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_employee_get_permission_denied_employee(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('employee-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_create_valid(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-list')
        data = {
            "employee_id": "EMP8888",
            "first_name": "New",
            "last_name": "Employee",
            "email": "new.emp@company.local",
            "phone": "9998887776",
            "salary": 1400000.00,
            "joining_date": "2026-06-01",
            "designation": "QA Engineer",
            "department": self.dept.id,
            "status": "active"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['employee_id'], "EMP8888")

    def test_employee_create_permission_denied(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('employee-v1-list')
        data = {
            "employee_id": "EMP8888",
            "first_name": "New",
            "last_name": "Employee",
            "email": "new.emp@company.local",
            "phone": "9998887776",
            "salary": 1400000.00,
            "joining_date": "2026-06-01",
            "designation": "QA Engineer",
            "department": self.dept.id,
            "status": "active"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_create_invalid_data(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-list')
        # Email format is wrong, employee_id missing
        data = {
            "first_name": "New",
            "last_name": "Employee",
            "email": "bad-email",
            "phone": "9998887776",
            "salary": 1400000.00,
            "joining_date": "2026-06-01",
            "designation": "QA Engineer",
            "department": self.dept.id,
            "status": "active"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data['success'])
        self.assertEqual(response.data['message'], "Validation Failed")
        self.assertIn('employee_id', response.data['errors'])
        self.assertIn('email', response.data['errors'])

    def test_employee_update_valid(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-detail', args=[self.emp.id])
        data = {
            "first_name": "AliceUpdated",
            "salary": 650000.00
        }
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['first_name'], "AliceUpdated")
        
        # Verify in DB because salary is write-only in API V1 response
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.salary, 650000.00)

    def test_employee_update_permission_denied(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('employee-v1-detail', args=[self.emp.id])
        data = {
            "first_name": "AliceUpdated"
        }
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_update_invalid_data(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-detail', args=[self.emp.id])
        # salary negative (triggers validate_salary_not_negative in serializer)
        data = {
            "salary": -200000.00
        }
        response = self.client.patch(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_employee_delete_valid(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-detail', args=[self.emp.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Employee.objects.filter(id=self.emp.id).exists())

    def test_employee_delete_permission_denied_hr(self):
        self.client.force_authenticate(user=self.hr_user)
        url = reverse('employee-v1-detail', args=[self.emp.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # ================= DEPARTMENT API TESTS =================
    def test_department_get_list_valid(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('department-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])

    def test_department_get_unauthorized(self):
        url = reverse('department-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_department_create_valid(self):
        self.client.force_authenticate(user=self.hr_user)
        url = reverse('department-v1-list')
        data = {
            "name": "Human Resources",
            "description": "HR Dept"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['name'], "Human Resources")

    def test_department_create_permission_denied(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('department-v1-list')
        data = {
            "name": "Human Resources",
            "description": "HR Dept"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_department_create_invalid_data(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-v1-list')
        # name is empty / missing
        data = {
            "description": "No Name Dept"
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # ================= PROFILE API TESTS =================
    def test_profile_get_valid(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('profile-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['email'], "employee@company.local")

    def test_profile_get_unauthorized(self):
        url = reverse('profile-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_put_valid(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('profile-v1')
        data = {
            "phone": "9876543210"
        }
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertEqual(response.data['data']['phone'], "9876543210")
        
        # Verify sync to Employee record
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.phone, "9876543210")

    # ================= DASHBOARD STATS API TESTS =================
    def test_dashboard_get_valid(self):
        self.client.force_authenticate(user=self.manager_user)
        url = reverse('dashboard-stats-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['success'])
        self.assertIn('total_employees', response.data['data'])

    def test_dashboard_get_permission_denied(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('dashboard-stats-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_get_unauthorized(self):
        url = reverse('dashboard-stats-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # ================= SEARCH & PAGINATION & DEPT CRUD TESTS =================
    def test_employee_list_search(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-list')
        response = self.client.get(f"{url}?search=Mark")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['data']['results'] if 'data' in response.data else response.data
        self.assertTrue(any(e['first_name'] == 'Mark' for e in results))

    def test_employee_list_pagination(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('employee-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data['data'])
        self.assertIn('results', response.data['data'])

    def test_department_update_valid(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-v1-detail', args=[self.dept.id])
        data = {
            "name": "Engineering Updated",
            "description": "Updated Description"
        }
        response = self.client.put(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['name'], "Engineering Updated")

    def test_department_delete_valid(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('department-v1-detail', args=[self.dept.id])
        response = self.client.delete(url)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT])
