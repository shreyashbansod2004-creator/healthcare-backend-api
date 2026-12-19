from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.test import APITestCase

from doctors.models import Doctor
from patients.models import Patient

from .models import PatientDoctorMapping


class PatientDoctorMappingAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(
            email="mapping-owner@example.test",
            name="Mapping Owner",
            password="assessment-test-password",
        )
        self.other_user = User.objects.create_user(
            email="mapping-other@example.test",
            name="Other User",
            password="assessment-test-password",
        )
        self.patient = Patient.objects.create(
            created_by=self.owner,
            name="Owned Patient",
            age=42,
            gender="unspecified",
            address="Example address",
            phone="000-000-0000",
        )
        self.foreign_patient = Patient.objects.create(
            created_by=self.other_user,
            name="Foreign Patient",
            age=35,
            gender="unspecified",
            address="Other address",
            phone="000-000-0001",
        )
        self.doctor = Doctor.objects.create(
            created_by=self.other_user,
            name="Example Doctor",
            specialization="General Practice",
            email="mapping-doctor@example.test",
            phone="000-000-0002",
            experience_years=5,
        )
        self.client.force_authenticate(user=self.owner)

    def mapping_payload(self, patient=None, doctor=None, **extra):
        payload = {
            "patient": patient or self.patient.pk,
            "doctor": doctor or self.doctor.pk,
        }
        payload.update(extra)
        return payload

    def test_create_sets_assigner_and_lists_only_owned_patient_mappings(self):
        response = self.client.post(
            "/api/mappings/",
            self.mapping_payload(assigned_by=self.other_user.pk),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        mapping = PatientDoctorMapping.objects.get(pk=response.data["id"])
        self.assertEqual(mapping.assigned_by, self.owner)

        foreign_doctor = Doctor.objects.create(
            created_by=self.other_user,
            name="Foreign Doctor",
            specialization="Cardiology",
            email="foreign-doctor@example.test",
            phone="000-000-0003",
        )
        PatientDoctorMapping.objects.create(
            patient=self.foreign_patient,
            doctor=foreign_doctor,
            assigned_by=self.other_user,
        )

        list_response = self.client.get("/api/mappings/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [item["id"] for item in list_response.data],
            [mapping.pk],
        )

    def test_duplicate_mapping_is_rejected(self):
        payload = self.mapping_payload()
        first_response = self.client.post(
            "/api/mappings/",
            payload,
            format="json",
        )
        duplicate_response = self.client.post(
            "/api/mappings/",
            payload,
            format="json",
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            duplicate_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(PatientDoctorMapping.objects.count(), 1)

    def test_database_unique_constraint_rejects_duplicate_pair(self):
        PatientDoctorMapping.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            assigned_by=self.owner,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PatientDoctorMapping.objects.create(
                    patient=self.patient,
                    doctor=self.doctor,
                    assigned_by=self.owner,
                )

    def test_patient_detail_returns_assigned_doctors(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            assigned_by=self.owner,
        )

        response = self.client.get(f"/api/mappings/{self.patient.pk}/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([doctor["id"] for doctor in response.data], [self.doctor.pk])
        self.assertEqual(mapping.patient_id, self.patient.pk)

    def test_delete_mapping_returns_no_content_and_list_becomes_empty(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            assigned_by=self.owner,
        )

        delete_response = self.client.delete(f"/api/mappings/{mapping.pk}/")
        list_response = self.client.get("/api/mappings/")

        self.assertEqual(
            delete_response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data, [])
        self.assertFalse(
            PatientDoctorMapping.objects.filter(pk=mapping.pk).exists()
        )

    def test_other_users_patient_and_mapping_are_not_accessible(self):
        foreign_mapping = PatientDoctorMapping.objects.create(
            patient=self.foreign_patient,
            doctor=self.doctor,
            assigned_by=self.other_user,
        )

        self.assertEqual(
            self.client.get(
                f"/api/mappings/{self.foreign_patient.pk}/"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(
                f"/api/mappings/{foreign_mapping.pk}/"
            ).status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertTrue(
            PatientDoctorMapping.objects.filter(pk=foreign_mapping.pk).exists()
        )

    def test_invalid_or_foreign_patient_and_invalid_doctor_are_rejected(self):
        invalid_patient = self.client.post(
            "/api/mappings/",
            self.mapping_payload(patient=999999),
            format="json",
        )
        foreign_patient = self.client.post(
            "/api/mappings/",
            self.mapping_payload(patient=self.foreign_patient.pk),
            format="json",
        )
        invalid_doctor = self.client.post(
            "/api/mappings/",
            self.mapping_payload(doctor=999999),
            format="json",
        )

        for response in (invalid_patient, foreign_patient, invalid_doctor):
            self.assertEqual(
                response.status_code,
                status.HTTP_400_BAD_REQUEST,
            )

    def test_mapping_endpoints_require_authentication(self):
        mapping = PatientDoctorMapping.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            assigned_by=self.owner,
        )
        self.client.force_authenticate(user=None)

        responses = (
            self.client.get("/api/mappings/"),
            self.client.post(
                "/api/mappings/",
                self.mapping_payload(),
                format="json",
            ),
            self.client.get(f"/api/mappings/{self.patient.pk}/"),
            self.client.delete(f"/api/mappings/{mapping.pk}/"),
        )

        for response in responses:
            self.assertEqual(
                response.status_code,
                status.HTTP_401_UNAUTHORIZED,
            )
