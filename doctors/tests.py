from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Doctor


class DoctorAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            email="doctor-owner@example.test",
            name="Doctor Owner",
            password="assessment-test-password",
        )
        self.other_user = User.objects.create_user(
            email="doctor-other@example.test",
            name="Other User",
            password="assessment-test-password",
        )
        self.client.force_authenticate(user=self.owner)

    def doctor_payload(self, **overrides):
        payload = {
            "name": "Example Doctor",
            "specialization": "General Practice",
            "email": "doctor@example.test",
            "phone": "000-000-0000",
            "experience_years": 5,
        }
        payload.update(overrides)
        return payload

    def test_owner_can_create_retrieve_update_and_delete_doctor(self):
        response = self.client.post(
            "/api/doctors/",
            self.doctor_payload(created_by=self.other_user.pk),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        doctor_id = response.data["id"]
        doctor = Doctor.objects.get(pk=doctor_id)
        self.assertEqual(doctor.created_by, self.owner)

        detail_url = f"/api/doctors/{doctor_id}/"
        self.assertEqual(
            self.client.get(detail_url).status_code,
            status.HTTP_200_OK,
        )
        update_response = self.client.patch(
            detail_url,
            {"name": "Updated Doctor"},
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data["name"], "Updated Doctor")

        delete_response = self.client.delete(detail_url)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Doctor.objects.filter(pk=doctor_id).exists())

    def test_authenticated_users_can_read_any_doctor(self):
        doctor = Doctor.objects.create(
            created_by=self.other_user,
            **self.doctor_payload(),
        )
        self.client.force_authenticate(user=self.owner)

        list_response = self.client.get("/api/doctors/")
        detail_response = self.client.get(f"/api/doctors/{doctor.pk}/")

        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertIn(doctor.pk, [item["id"] for item in list_response.data])
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)

    def test_only_creator_can_update_or_delete_doctor(self):
        doctor = Doctor.objects.create(
            created_by=self.other_user,
            **self.doctor_payload(),
        )
        detail_url = f"/api/doctors/{doctor.pk}/"

        update_response = self.client.patch(
            detail_url,
            {"name": "Unauthorized Update"},
            format="json",
        )
        delete_response = self.client.delete(detail_url)

        self.assertEqual(
            update_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            delete_response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        doctor.refresh_from_db()
        self.assertEqual(doctor.name, "Example Doctor")

    def test_doctor_rejects_invalid_input_and_unknown_id(self):
        invalid_response = self.client.post(
            "/api/doctors/",
            self.doctor_payload(email="not-an-email"),
            format="json",
        )
        missing_response = self.client.get("/api/doctors/999999/")

        self.assertEqual(
            invalid_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            missing_response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_doctor_endpoints_require_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/doctors/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
