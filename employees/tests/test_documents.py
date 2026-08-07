import os
import shutil
from unittest.mock import patch
from django.urls import reverse
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from accounts.models import User
from departments.models import Department
from employees.models import Employee
from documents.models import EmployeeDocument

class DocumentAPITests(APITestCase):
    client: APIClient

    def setUp(self):
        # Disable throttling for test execution stability
        from rest_framework.throttling import SimpleRateThrottle
        self.throttle_patcher = patch.object(SimpleRateThrottle, 'allow_request', return_value=True)
        self.throttle_patcher.start()

        # Create department
        self.dept = Department.objects.create(name="Engineering", description="Eng Dept")

        # Create Admin, Employee 1, Employee 2 users/profiles
        self.admin_user = User.objects.create_user(
            email="admin@company.local", username="admin@company.local",
            employee_id="ADM001", role="ADMIN", password="testpassword123"
        )
        self.admin_emp = Employee.objects.create(
            employee_id="ADM001", first_name="Admin", last_name="User",
            email="admin@company.local", phone="1111111111", salary=900000.00,
            joining_date="2026-01-01", designation="SysAdmin", department=self.dept, status="active"
        )

        self.emp1_user = User.objects.create_user(
            email="emp1@company.local", username="emp1@company.local",
            employee_id="EMP1001", role="EMPLOYEE", password="testpassword123"
        )
        self.emp1 = Employee.objects.create(
            employee_id="EMP1001", first_name="Alice", last_name="Smith",
            email="emp1@company.local", phone="2222222222", salary=500000.00,
            joining_date="2026-01-01", designation="Developer", department=self.dept, status="active"
        )

        self.emp2_user = User.objects.create_user(
            email="emp2@company.local", username="emp2@company.local",
            employee_id="EMP1002", role="EMPLOYEE", password="testpassword123"
        )
        self.emp2 = Employee.objects.create(
            employee_id="EMP1002", first_name="Bob", last_name="Jones",
            email="emp2@company.local", phone="3333333333", salary=550000.00,
            joining_date="2026-01-01", designation="Designer", department=self.dept, status="active"
        )

        # Upload a dummy file for tests
        self.fake_pdf = SimpleUploadedFile("resume.pdf", b"%PDF-1.4...", content_type="application/pdf")
        self.doc1 = EmployeeDocument.objects.create(
            employee=self.emp1,
            document_name="Alice Resume",
            document_type="Resume",
            file=self.fake_pdf
        )

    def tearDown(self):
        self.throttle_patcher.stop()
        # Clean up uploaded media test files
        media_doc_dir = os.path.join(settings.MEDIA_ROOT, 'documents')
        if os.path.exists(media_doc_dir):
            shutil.rmtree(media_doc_dir, ignore_errors=True)

    def test_admin_can_view_all_documents(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('document-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return both docs if they exist. Here only 1 is created.
        results = response.data['results'] if 'results' in response.data else response.data
        self.assertTrue(len(results) >= 1)

    def test_employee_can_view_only_own_documents(self):
        self.client.force_authenticate(user=self.emp1_user)
        url = reverse('document-v1-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['document_name'], "Alice Resume")

        # Employee 2 should see 0 documents
        self.client.force_authenticate(user=self.emp2_user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(results), 0)

    def test_employee_upload_document(self):
        self.client.force_authenticate(user=self.emp1_user)
        url = reverse('document-v1-list')
        new_pdf = SimpleUploadedFile("degree.pdf", b"%PDF-1.4 test degree", content_type="application/pdf")
        data = {
            "employee": self.emp1.id,
            "document_name": "Alice Degree",
            "document_type": "Degree Certificate",
            "file": new_pdf
        }
        response = self.client.post(url, data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['document_name'], "Alice Degree")

    def test_employee_download_own_document_not_found_on_disk(self):
        self.client.force_authenticate(user=self.emp1_user)
        # Physically remove file from disk
        if self.doc1.file and os.path.exists(self.doc1.file.path):
            os.remove(self.doc1.file.path)
        url = reverse('document-v1-download', args=[self.doc1.id])
        response = self.client.get(url)
        # Should return 404 since the actual file was not written to disk or got cleared
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employee_download_own_document_success(self):
        self.client.force_authenticate(user=self.emp1_user)
        # Create a file physically on disk to test download
        file_dir = os.path.dirname(self.doc1.file.path)
        os.makedirs(file_dir, exist_ok=True)
        with open(self.doc1.file.path, 'wb') as f:
            f.write(b"%PDF-1.4 test success")

        url = reverse('document-v1-download', args=[self.doc1.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/pdf')

    def test_employee_cannot_download_other_document(self):
        self.client.force_authenticate(user=self.emp2_user)
        url = reverse('document-v1-download', args=[self.doc1.id])
        response = self.client.get(url)
        # DRF returns 404 secure not found for object queries outside user query bounds
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_employee_delete_own_document(self):
        self.client.force_authenticate(user=self.emp1_user)
        url = reverse('document-v1-detail', args=[self.doc1.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(EmployeeDocument.objects.filter(id=self.doc1.id).exists())
