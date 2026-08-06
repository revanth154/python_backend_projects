from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Department

User = get_user_model()


class DepartmentAPITests(APITestCase):
    def setUp(self):
        self.hr = User.objects.create_user(username='hr1', email='hr1@example.com', password='Pass1234', role='hr')
        self.client.force_authenticate(user=self.hr)

    def test_create_department(self):
        response = self.client.post('/api/v1/departments/', {'name': 'Finance', 'code': 'FIN'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_unique_code_enforced(self):
        Department.objects.create(name='HR', code='HRD')
        response = self.client.post('/api/v1/departments/', {'name': 'Human Resources', 'code': 'HRD'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_statistics_endpoint(self):
        Department.objects.create(name='IT', code='ITD')
        response = self.client.get('/api/v1/departments/statistics/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
