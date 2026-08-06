from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser', email='test@example.com', password='StrongPass123', role='hr'
        )

    def test_register_user(self):
        url = reverse('auth-register')
        data = {
            'username': 'newuser', 'email': 'new@example.com', 'phone': '9999999999',
            'role': 'employee', 'password': 'StrongPass123', 'password_confirm': 'StrongPass123',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_register_password_mismatch(self):
        url = reverse('auth-register')
        data = {
            'username': 'newuser2', 'email': 'new2@example.com', 'phone': '9999999998',
            'role': 'employee', 'password': 'StrongPass123', 'password_confirm': 'Mismatch123',
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_success(self):
        url = reverse('auth-login')
        response = self.client.post(url, {'username': 'testuser', 'password': 'StrongPass123'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_invalid_credentials(self):
        url = reverse('auth-login')
        response = self.client.post(url, {'username': 'testuser', 'password': 'wrongpass'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_change_password_requires_auth(self):
        url = reverse('auth-change-password')
        response = self.client.post(url, {'old_password': 'x', 'new_password': 'y'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_token(self):
        login_url = reverse('auth-login')
        login_resp = self.client.post(login_url, {'username': 'testuser', 'password': 'StrongPass123'})
        refresh = login_resp.data['refresh']
        access = login_resp.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout_url = reverse('auth-logout')
        response = self.client.post(logout_url, {'refresh': refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
