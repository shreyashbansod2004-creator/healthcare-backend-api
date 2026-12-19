from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase


class RegistrationAndJWTTests(APITestCase):
    def test_registration_hashes_password_and_returns_public_fields(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Test User",
                "email": "registration@example.test",
                "password": "assessment-test-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data),
            {"name", "email"},
        )
        user = get_user_model().objects.get(email="registration@example.test")
        self.assertNotEqual(user.password, "assessment-test-password")
        self.assertTrue(user.check_password("assessment-test-password"))

    def test_registration_rejects_short_password_and_duplicate_email(self):
        User = get_user_model()
        User.objects.create_user(
            email="existing@example.test",
            name="Existing User",
            password="assessment-test-password",
        )

        short_password_response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Test User",
                "email": "short@example.test",
                "password": "short",
            },
            format="json",
        )
        duplicate_email_response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Another User",
                "email": "existing@example.test",
                "password": "assessment-test-password",
            },
            format="json",
        )

        self.assertEqual(
            short_password_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            duplicate_email_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_rejects_common_password(self):
        response = self.client.post(
            "/api/auth/register/",
            {
                "name": "Test User",
                "email": "common-password@example.test",
                "password": "password123",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(
            get_user_model().objects.filter(
                email="common-password@example.test"
            ).exists()
        )

    def test_login_returns_jwt_usable_for_protected_api(self):
        User = get_user_model()
        User.objects.create_user(
            email="jwt@example.test",
            name="JWT User",
            password="assessment-test-password",
        )

        response = self.client.post(
            "/api/auth/login/",
            {
                "email": "jwt@example.test",
                "password": "assessment-test-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )
        protected_response = self.client.get("/api/patients/")
        self.assertEqual(protected_response.status_code, status.HTTP_200_OK)
