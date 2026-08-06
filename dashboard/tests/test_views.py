from rest_framework.test import APITestCase
from rest_framework import status


class DashboardTest(APITestCase):


    def test_dashboard_access(self):

        response = self.client.get(
            "/api/v1/dashboard/"
        )


        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )