from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from departments.models import Department
from employees.models import Employee
from documents.models import Document
from documents.serializers import DocumentSerializer


class DocumentSerializerTest(TestCase):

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

        self.file = SimpleUploadedFile(
            "resume.pdf",
            b"dummy pdf content",
            content_type="application/pdf",
        )

        self.document = Document.objects.create(
            employee=self.employee,
            document_type="RESUME",
            file=self.file,
        )

    def test_serializer_contains_expected_fields(self):

        data = DocumentSerializer(self.document).data

        expected_fields = {
            "id",
            "employee",
            "document_type",
            "file",
            "uploaded_at",
        }

        self.assertEqual(
            set(data.keys()),
            expected_fields,
        )

    def test_serializer_data(self):

        serializer = DocumentSerializer(self.document)

        self.assertEqual(
            serializer.data["employee"],
            self.employee.id,
        )

        self.assertEqual(
            serializer.data["document_type"],
            "RESUME",
        )

    def test_serializer_valid_data(self):

        file = SimpleUploadedFile(
            "aadhaar.pdf",
            b"pdf content",
            content_type="application/pdf",
        )

        data = {
            "employee": self.employee.id,
            "document_type": "AADHAAR",
            "file": file,
        }

        serializer = DocumentSerializer(data=data)

        self.assertTrue(
            serializer.is_valid(),
        )

    def test_serializer_invalid_extension(self):

        file = SimpleUploadedFile(
            "virus.exe",
            b"dummy",
            content_type="application/octet-stream",
        )

        data = {
            "employee": self.employee.id,
            "document_type": "OTHER",
            "file": file,
        }

        serializer = DocumentSerializer(data=data)

        self.assertFalse(
            serializer.is_valid(),
        )

        self.assertIn(
            "file",
            serializer.errors,
        )

    def test_serializer_invalid_file_size(self):

        big_file = SimpleUploadedFile(
            "large.pdf",
            b"a" * (6 * 1024 * 1024),
            content_type="application/pdf",
        )

        data = {
            "employee": self.employee.id,
            "document_type": "OTHER",
            "file": big_file,
        }

        serializer = DocumentSerializer(data=data)

        self.assertFalse(
            serializer.is_valid(),
        )

        self.assertIn(
            "file",
            serializer.errors,
        )