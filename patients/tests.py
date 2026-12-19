from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Patient


class PatientAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            email="patient-owner@example.test",
            name="Patient Owner",
            password="assessment-test-password",
        )
        self.other_user = User.objects.create_user(
            email="patient-other@example.test",
            name="Other User",
            password="assessment-test-password",
        )
        self.client.force_authenticate(user=self.owner)

    def patient_payload(self, **overrides):
        payload = {
            "name": "Example Patient",
            "age": 42,
            "gender": "unspecified",
            "address": "Example address",
            "phone": "000-000-0000",
            "medical_history": "",
        }
        payload.update(overrides)
        return payload

    def test_owner_can_create_retrieve_update_and_delete_patient(self):
        response = self.client.post(
            "/api/patients/",
            self.patient_payload(created_by=self.other_user.pk),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        patient_id = response.data["id"]
        patient = Patient.objects.get(pk=patient_id)
        self.assertEqual(patient.created_by, self.owner)

        detail_url = f"/api/patients/{patient_id}/"
        retrieve_response = self.client.get(detail_url)
        self.assertEqual(retrieve_response.status_code, status.HTTP_200_OK)

        update_response = self.client.patch(
            detail_url,
            {"name": "Updated Patient"},
            format="json",
        )
        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertEqual(update_response.data["name"], "Updated Patient")

        delete_response = self.client.delete(detail_url)
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Patient.objects.filter(pk=patient_id).exists())

    def test_patient_list_and_detail_are_owner_scoped(self):
        own_patient = Patient.objects.create(
            created_by=self.owner,
            **self.patient_payload(name="Owned Patient"),
        )
        foreign_patient = Patient.objects.create(
            created_by=self.other_user,
            **self.patient_payload(name="Foreign Patient"),
        )

        list_response = self.client.get("/api/patients/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["id"] for item in list_response.data],
            [own_patient.pk],
        )

        foreign_detail_url = f"/api/patients/{foreign_patient.pk}/"
        self.assertEqual(
            self.client.get(foreign_detail_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.patch(
                foreign_detail_url,
                {"name": "Attempted Update"},
                format="json",
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(foreign_detail_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        foreign_patient.refresh_from_db()
        self.assertEqual(foreign_patient.name, "Foreign Patient")

    def test_patient_rejects_invalid_input_and_unknown_id(self):
        invalid_response = self.client.post(
            "/api/patients/",
            self.patient_payload(age=-1),
            format="json",
        )
        missing_response = self.client.get("/api/patients/999999/")

        self.assertEqual(
            invalid_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            missing_response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_patient_endpoints_require_authentication(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/patients/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
