from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from payroll.models import Payroll
from payroll.serializers import PayrollSerializer


class PayrollSerializerTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
        )

        self.payroll = Payroll.objects.create(
            employee=self.employee,
            month=7,
            year=2026,
            basic_salary=50000,
            allowances=5000,
            deductions=1000,
            net_salary=54000,
        )

    def test_serializer_contains_expected_fields(self):

        data = PayrollSerializer(self.payroll).data

        expected_fields = {
            "id",
            "employee",
            "employee_name",
            "month",
            "year",
            "basic_salary",
            "allowances",
            "deductions",
            "net_salary",
            "generated_at",
        }

        self.assertEqual(
            set(data.keys()),
            expected_fields,
        )

    def test_serializer_data(self):

        serializer = PayrollSerializer(self.payroll)

        self.assertEqual(
            serializer.data["employee"],
            self.employee.id,
        )

        self.assertEqual(
            serializer.data["month"],
            7,
        )

        self.assertEqual(
            serializer.data["year"],
            2026,
        )

        self.assertEqual(
            serializer.data["basic_salary"],
            "50000.00",
        )

        self.assertEqual(
            serializer.data["allowances"],
            "5000.00",
        )

        self.assertEqual(
            serializer.data["deductions"],
            "1000.00",
        )

        self.assertEqual(
            serializer.data["net_salary"],
            "54000.00",
        )

    def test_serializer_valid_data(self):

        data = {
            "employee": self.employee.id,
            "month": 8,
            "year": 2026,
            "basic_salary": "60000.00",
            "allowances": "6000.00",
            "deductions": "2000.00",
        }

        serializer = PayrollSerializer(data=data)

        self.assertTrue(
            serializer.is_valid(),
        )

    def test_serializer_invalid_data(self):
        """
        Test serializer with invalid data.
        """

        data = {
            "employee": self.employee.id,
            "month": "",
            "year": "",
            "basic_salary": "",
        }

        serializer = PayrollSerializer(data=data)

        self.assertFalse(
            serializer.is_valid(),
        )

        self.assertIn(
            "month",
            serializer.errors,
        )

        self.assertIn(
            "year",
            serializer.errors,
        )

        self.assertIn(
            "basic_salary",
            serializer.errors,
        )

        # net_salary is read-only
        self.assertNotIn(
            "net_salary",
            serializer.errors,
        )