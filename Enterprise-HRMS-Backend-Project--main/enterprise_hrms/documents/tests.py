from datetime import date
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from departments.models import Department
from employees.models import Employee

User = get_user_model()


class DocumentAPITests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Legal', code='LEG')
        self.employee = Employee.objects.create(
            employee_id='EMP800', first_name='Doc', last_name='Ument', email='doc@example.com',
            phone='1231231234', dob=date(1990, 1, 1), gender='male', department=self.dept,
            designation='Clerk', salary=20000, joining_date=date.today(),
        )
        self.hr = User.objects.create_user(username='hr4', email='hr4@example.com', password='Pass1234', role='hr')
        self.client.force_authenticate(user=self.hr)

    def test_upload_document(self):
        file = SimpleUploadedFile('resume.pdf', b'%PDF-1.4 dummy content', content_type='application/pdf')
        response = self.client.post('/api/v1/documents/', {
            'employee': self.employee.id, 'document_type': 'resume', 'file': file,
        }, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_reject_unsupported_extension(self):
        file = SimpleUploadedFile('virus.exe', b'binary', content_type='application/octet-stream')
        response = self.client.post('/api/v1/documents/', {
            'employee': self.employee.id, 'document_type': 'other', 'file': file,
        }, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_documents(self):
        response = self.client.get('/api/v1/documents/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
