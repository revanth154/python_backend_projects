"""
Module 12: Documents - Upload / Download tests, plus mocked file
upload handling (Module 7).
"""
import shutil
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from documents.models import Document
from employees.tests.factories import make_employee, make_user

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class DocumentUploadDownloadTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = make_user(role="HR", username="doc_hr")
        self.employee = make_employee(employee_id="DOCEMP1")
        access = AccessToken.for_user(self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

    def test_upload_valid_file(self):
        file = SimpleUploadedFile("resume.pdf", b"%PDF-1.4 fake pdf content", content_type="application/pdf")
        response = self.client.post("/api/v1/documents/", {"employee": self.employee.id, "file": file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Document.objects.count(), 1)

    def test_upload_rejects_unsupported_extension(self):
        file = SimpleUploadedFile("script.exe", b"binary", content_type="application/octet-stream")
        response = self.client.post("/api/v1/documents/", {"employee": self.employee.id, "file": file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_missing_file(self):
        response = self.client.post("/api/v1/documents/", {"employee": self.employee.id}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_rejects_oversized_file(self):
        big_file = SimpleUploadedFile("big.pdf", b"0" * (6 * 1024 * 1024), content_type="application/pdf")
        response = self.client.post("/api/v1/documents/", {"employee": self.employee.id, "file": big_file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_download_uploaded_document(self):
        file = SimpleUploadedFile("id_proof.png", b"\x89PNG fakecontent", content_type="image/png")
        create_response = self.client.post("/api/v1/documents/", {"employee": self.employee.id, "file": file}, format="multipart")
        doc_id = create_response.data["id"]
        response = self.client.get(f"/api/v1/documents/{doc_id}/download/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.get("Content-Disposition", "").startswith("attachment"))

    def test_upload_requires_authentication(self):
        self.client.credentials()  # clear auth
        file = SimpleUploadedFile("resume.pdf", b"%PDF-1.4", content_type="application/pdf")
        response = self.client.post("/api/v1/documents/", {"employee": self.employee.id, "file": file}, format="multipart")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
