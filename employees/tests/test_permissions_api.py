from django.urls import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll
from attendance.models import Attendance
from unittest.mock import patch

# Force Celery eager mode during testing to prevent connection attempts to Redis broker
from company_portal.celery import app as celery_app
celery_app.conf.update(
    task_always_eager=True,
    task_eager_propagates=True,
)

class PermissionsAPITest(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        # 1. Setup departments
        self.dept = Department.objects.create(name="Engineering", description="Engineering Department")
        self.dept_sales = Department.objects.create(name="Sales", description="Sales Department")

        # 2. Setup user roles
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123",
            first_name="Admin", last_name="User"
        )
        
        self.hr_user = User.objects.create_user(
            email="hr@company.local", username="hr@company.local",
            employee_id="HR001", role="HR", password="testpassword123",
            first_name="Helen", last_name="Rose"
        )
        self.hr_emp = Employee.objects.create(
            employee_id="HR001", first_name="Helen", last_name="Rose",
            email="hr@company.local", phone="1234567890", salary=600000.00,
            joining_date="2026-01-01", designation="HR Specialist",
            department=self.dept, status="active"
        )

        self.employee_user = User.objects.create_user(
            email="emp1@company.local", username="emp1@company.local",
            employee_id="EMP8001", role="EMPLOYEE", password="testpassword123",
            first_name="Alice", last_name="Smith"
        )
        self.emp1 = Employee.objects.create(
            employee_id="EMP8001", first_name="Alice", last_name="Smith",
            email="emp1@company.local", phone="1234567891", salary=500000.00,
            joining_date="2026-01-01", designation="Developer",
            department=self.dept, status="active"
        )

        self.other_employee_user = User.objects.create_user(
            email="emp2@company.local", username="emp2@company.local",
            employee_id="EMP8002", role="EMPLOYEE", password="testpassword123",
            first_name="Bob", last_name="Jones"
        )
        self.emp2 = Employee.objects.create(
            employee_id="EMP8002", first_name="Bob", last_name="Jones",
            email="emp2@company.local", phone="1234567892", salary=550000.00,
            joining_date="2026-01-01", designation="Designer",
            department=self.dept_sales, status="active"
        )

        # 3. Setup records for payroll and attendance
        self.emp1_payroll = Payroll.objects.create(
            employee=self.emp1,
            month="2026-06",
            net_salary=500000.00
        )
        self.emp2_payroll = Payroll.objects.create(
            employee=self.emp2,
            month="2026-06",
            net_salary=550000.00
        )

        self.emp1_attendance = Attendance.objects.create(
            employee=self.emp1,
            date="2026-07-15",
            status="present"
        )
        self.emp2_attendance = Attendance.objects.create(
            employee=self.emp2,
            date="2026-07-15",
            status="present"
        )

    def tearDown(self):
        self.throttle_patcher.stop()

    # ================= ADMIN ACCESS VERIFICATION =================
    def test_admin_full_access(self):
        self.client.force_authenticate(user=self.admin_user)
        
        # CRUD Employees
        emp_url_list = reverse('employee-v1-list')
        emp_url_detail = reverse('employee-v1-detail', args=[self.emp2.id])
        
        # Read
        response = self.client.get(emp_url_list)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Update
        response = self.client.patch(emp_url_detail, {"first_name": "BobUpdated"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Delete
        response = self.client.delete(emp_url_detail)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # CRUD Departments
        dept_url_list = reverse('department-v1-list')
        dept_url_detail = reverse('department-v1-detail', args=[self.dept_sales.id])
        
        # Create
        response = self.client.post(dept_url_list, {"name": "QA", "description": "QA Dept"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Delete
        response = self.client.delete(dept_url_detail)
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT])

    # ================= HR ACCESS VERIFICATION =================
    def test_hr_cannot_delete_employee(self):
        self.client.force_authenticate(user=self.hr_user)
        url = reverse('employee-v1-detail', args=[self.emp1.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_cannot_delete_payroll(self):
        self.client.force_authenticate(user=self.hr_user)
        url = reverse('payroll-v1-detail', args=[self.emp1_payroll.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_hr_can_create_update_read_employee_and_payroll(self):
        self.client.force_authenticate(user=self.hr_user)
        
        # Read employees
        url_emp = reverse('employee-v1-list')
        response = self.client.get(url_emp)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Create employee
        data_emp = {
            "employee_id": "EMP8005", "first_name": "Dave", "last_name": "Miller",
            "email": "dave@company.local", "phone": "1234567895", "salary": 450000.00,
            "joining_date": "2026-01-01", "designation": "Developer",
            "department": self.dept.id, "status": "active"
        }
        response = self.client.post(url_emp, data_emp, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        # Create Payroll
        url_pay = reverse('payroll-v1-list')
        data_pay = {
            "employee": self.emp1.id,
            "month": "2026-07",
            "net_salary": 500000.00
        }
        response = self.client.post(url_pay, data_pay, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    # ================= EMPLOYEE ACCESS VERIFICATION =================
    def test_employee_can_view_own_profile(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('profile-v1')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['data']['email'], "emp1@company.local")

    def test_employee_can_view_own_user_record(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('user-v1-detail', args=[self.employee_user.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_view_other_users(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('user-v1-detail', args=[self.other_employee_user.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employee_cannot_view_any_employees_detail_or_list(self):
        self.client.force_authenticate(user=self.employee_user)
        
        # List
        url_list = reverse('employee-v1-list')
        response = self.client.get(url_list)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Detail
        url_detail = reverse('employee-v1-detail', args=[self.emp1.id])
        response = self.client.get(url_detail)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_employee_can_view_own_attendance(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('attendance-v1-detail', args=[self.emp1_attendance.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_view_other_attendance(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('attendance-v1-detail', args=[self.emp2_attendance.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employee_can_view_own_payroll(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('payroll-v1-detail', args=[self.emp1_payroll.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_employee_cannot_view_other_payroll(self):
        self.client.force_authenticate(user=self.employee_user)
        url = reverse('payroll-v1-detail', args=[self.emp2_payroll.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
