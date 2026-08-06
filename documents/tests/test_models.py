from django.db import IntegrityError
from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from documents.models import Document


class DocumentModelTest(TestCase):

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

        self.document = Document.objects.create(
            employee=self.employee,
            document_type="RESUME",
            file="documents/resume.pdf",
        )

    def test_create_document(self):

        self.assertEqual(
            self.document.employee,
            self.employee,
        )

    def test_document_fields(self):

        self.assertEqual(
            self.document.document_type,
            "RESUME",
        )

        self.assertEqual(
            str(self.document.file),
            "documents/resume.pdf",
        )

    def test_uploaded_at_created(self):

        self.assertIsNotNone(
            self.document.uploaded_at,
        )

    def test_string_representation(self):

        self.assertEqual(
            str(self.document),
            "EMP001 - RESUME",
        )

    def test_ordering(self):

        second = Document.objects.create(
            employee=self.employee,
            document_type="PAN",
            file="documents/pan.pdf",
        )

        documents = Document.objects.all()

        self.assertEqual(
            documents.first(),
            second,
        )

    def test_delete_employee_cascades_documents(self):

        self.employee.delete()

        self.assertEqual(
            Document.objects.count(),
            0,
        )