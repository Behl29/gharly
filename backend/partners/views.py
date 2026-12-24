from rest_framework import generics, permissions
from .models import PartnerProfile, PartnerAvailability , PartnerVerification , PartnerService , PartnerServiceArea
from .serializers import PartnerProfileSerializer, PartnerAvailabilitySerializer ,PartnerRegistrationSerializer , PartnerVerificationSerializer , PartnerKYCSubmissionSerializer, AdminPartnerVerificationSerializer , AdminPartnerApprovalSerializer , PartnerServiceSerializer , PartnerServiceAreaSerializer
from rest_framework.response import Response
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied



class IsPartner(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and hasattr(request.user, "partner_profile")


class PartnerProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsPartner]
    serializer_class=PartnerProfileSerializer
    def get_object(self): return self.request.user.partner_profile

class AvailabilityView(generics.ListCreateAPIView):
    permission_classes = [IsPartner]
    serializer_class=PartnerAvailabilitySerializer
    def get_queryset(self): return PartnerAvailability.objects.filter(partner=self.request.user.partner_profile)
    def perform_create(self, serializer): serializer.save(partner=self.request.user.partner_profile)

class PartnerRegistrationView(generics.CreateAPIView):
    queryset = PartnerProfile.objects.all()
    serializer_class = PartnerRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        partner = serializer.save()

        response_serializer = PartnerProfileSerializer(partner)

        return Response(
            response_serializer.data,
            status=201
        )    

class PartnerKYCView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsPartner]

    serializer_class = PartnerKYCSubmissionSerializer

    def get_object(self):
        return self.request.user.partner_profile

    def get(self, request, *args, **kwargs):
        partner = self.get_object()

        return Response({
            "verification_status": partner.verification_status,
            "aadhaar_verified": partner.aadhaar_verified,
            "aadhaar_last4": partner.aadhaar_last4,
            "aadhaar_reference_id": partner.aadhaar_reference_id,
            "verification_method": partner.verification_method,
            "verified_at": partner.verified_at,
        })

    def update(self, request, *args, **kwargs):

        partner = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        partner.aadhaar_last4 = serializer.validated_data[
            "aadhaar_last4"
        ]

        partner.aadhaar_reference_id = serializer.validated_data[
            "aadhaar_reference_id"
        ]

        partner.verification_method = serializer.validated_data[
            "verification_method"
        ]

        partner.verification_status = (
            PartnerProfile.VerificationStatus.PENDING
        )

        partner.aadhaar_verified = False
        partner.save()

        PartnerVerification.objects.update_or_create(
            partner=partner,
            defaults={}
        )

        return Response({
            "message": "KYC submitted successfully.",
            "verification_status": partner.verification_status,
            "aadhaar_verified": partner.aadhaar_verified,
        })

class AdminPartnerVerificationView(generics.UpdateAPIView):

    queryset = PartnerProfile.objects.all()
    serializer_class = AdminPartnerVerificationSerializer
    permission_classes = [
        permissions.IsAdminUser
    ]

    def update(self, request, *args, **kwargs):

        partner = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        action = serializer.validated_data["action"]
        admin_notes = serializer.validated_data.get(
            "admin_notes",
            ""
        )
        rejection_reason = serializer.validated_data.get(
            "rejection_reason",
            ""
        )

        verification, created = PartnerVerification.objects.get_or_create(
            partner=partner
        )

        verification.reviewed_by = request.user
        verification.reviewed_at = timezone.now()
        verification.admin_notes = admin_notes
        verification.rejection_reason = rejection_reason
        verification.save()

        if action == "VERIFY":

            partner.verification_status = (
                PartnerProfile.VerificationStatus.VERIFIED
            )

            partner.aadhaar_verified = True
            partner.verified_at = timezone.now()

        else:

            partner.verification_status = (
                PartnerProfile.VerificationStatus.REJECTED
            )

            partner.aadhaar_verified = False
            partner.verified_at = None

        partner.save()

        return Response({
            "message": (
                "Partner KYC verified successfully."
                if action == "VERIFY"
                else "Partner KYC rejected."
            ),
            "partner_id": partner.id,
            "verification_status": partner.verification_status,
            "aadhaar_verified": partner.aadhaar_verified,
            "verified_at": partner.verified_at,
        })

class AdminPartnerApprovalView(generics.UpdateAPIView):

    queryset = PartnerProfile.objects.all()
    serializer_class = AdminPartnerApprovalSerializer
    permission_classes = [
        permissions.IsAdminUser
    ]

    def update(self, request, *args, **kwargs):

        partner = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        action = serializer.validated_data["action"]
        admin_notes = serializer.validated_data.get(
            "admin_notes",
            ""
        )

        if action == "APPROVE":

            # Partner must be KYC verified first
            if partner.verification_status != PartnerProfile.VerificationStatus.VERIFIED:
                return Response(
                    {
                        "error": "Partner KYC must be verified before approval."
                    },
                    status=400
                )

            partner.approval_status = (
                PartnerProfile.ApprovalStatus.APPROVED
            )

        else:

            partner.approval_status = (
                PartnerProfile.ApprovalStatus.REJECTED
            )

        partner.save()

        return Response({
            "message": (
                "Partner approved successfully."
                if action == "APPROVE"
                else "Partner rejected successfully."
            ),
            "partner_id": partner.id,
            "verification_status": partner.verification_status,
            "approval_status": partner.approval_status,
            "admin_notes": admin_notes,
        })

class PartnerServiceView(generics.ListCreateAPIView):
    permission_classes = [IsPartner]

    serializer_class = PartnerServiceSerializer

    def get_queryset(self):
        return PartnerService.objects.filter(
            partner=self.request.user.partner_profile
        )

    def perform_create(self, serializer):

        partner = self.request.user.partner_profile

        # Only approved partners can select services
        if partner.approval_status != PartnerProfile.ApprovalStatus.APPROVED:

            raise PermissionDenied(
                "Partner must be approved before selecting services."
            )

        serializer.instance, _ = PartnerService.objects.get_or_create(
            partner=partner, service=serializer.validated_data["service"],
            defaults=serializer.validated_data)

class PartnerServiceAreaView(generics.ListCreateAPIView):
    permission_classes = [IsPartner]

    serializer_class = PartnerServiceAreaSerializer

    def get_queryset(self):
        return PartnerServiceArea.objects.filter(
            partner=self.request.user.partner_profile
        )

    def perform_create(self, serializer):

        partner = self.request.user.partner_profile

        if partner.approval_status != PartnerProfile.ApprovalStatus.APPROVED:
            
            raise PermissionDenied(
                "Partner must be approved before adding service areas."
            )

        data = serializer.validated_data
        serializer.instance, _ = PartnerServiceArea.objects.get_or_create(
            partner=partner, locality=data["locality"], pincode=data["pincode"], defaults=data)
