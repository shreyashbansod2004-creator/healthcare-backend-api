from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from doctors.models import Doctor
from doctors.serializers import DoctorSerializer
from patients.models import Patient

from .models import PatientDoctorMapping
from .serializers import PatientDoctorMappingSerializer


class MappingListCreateView(generics.ListCreateAPIView):
    serializer_class = PatientDoctorMappingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PatientDoctorMapping.objects.filter(
            patient__created_by=self.request.usercurl.exe 
        )

    def perform_create(self, serializer):
        patient = serializer.validated_data["patient"]
        doctor = serializer.validated_data["doctor"]

        if patient.created_by_id != self.request.user.pk:
            raise serializers.ValidationError(
                {"patient": ["You can only assign doctors to your own patients."]}
            )

        if PatientDoctorMapping.objects.filter(
            patient=patient,
            doctor=doctor,
        ).exists():
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        "This doctor is already assigned to this patient."
                    ]
                }
            )

        try:
            with transaction.atomic():
                serializer.save(assigned_by=self.request.user)
        except IntegrityError as exc:
            if PatientDoctorMapping.objects.filter(
                patient=patient,
                doctor=doctor,
            ).exists():
                raise serializers.ValidationError(
                    {
                        "non_field_errors": [
                            "This doctor is already assigned to this patient."
                        ]
                    }
                ) from exc

            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        "The mapping could not be created due to a database constraint."
                    ]
                }
            ) from exc


class MappingDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        patient = get_object_or_404(
            Patient,
            pk=id,
            created_by=request.user,
        )
        doctors = Doctor.objects.filter(patient_mappings__patient=patient)
        serializer = DoctorSerializer(doctors, many=True)
        return Response(serializer.data)

    def delete(self, request, id):
        mapping = get_object_or_404(
            PatientDoctorMapping.objects.select_related("patient"),
            pk=id,
            patient__created_by=request.user,
        )
        mapping.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
