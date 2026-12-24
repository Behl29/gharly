from rest_framework import serializers

from accounts.models import User
from .models import PartnerProfile, PartnerAvailability , PartnerVerification , PartnerService , PartnerServiceArea


class PartnerRegistrationSerializer(serializers.ModelSerializer):

    phone = serializers.CharField(
        write_only=True,
        max_length=15
    )

    email = serializers.EmailField(
        write_only=True,
        required=False,
        allow_blank=True
    )

    password = serializers.CharField(
        write_only=True,
        min_length=6
    )

    class Meta:
        model = PartnerProfile

        fields = [
            "phone",
            "email",
            "password",
            "first_name",
            "last_name",
            "experience_years",
            "bio",
        ]

    def validate_phone(self, value):
        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError("Enter a 10 digit phone number.")
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError(
                "This phone number is already registered."
            )

        return value

    def create(self, validated_data):

        phone = validated_data.pop("phone")
        email = validated_data.pop("email", "")
        password = validated_data.pop("password")

        user = User.objects.create_user(
            phone=phone,
            password=password,
            email=email,
            role=User.Role.PARTNER,
        )

        partner = PartnerProfile.objects.create(
            user=user,
            **validated_data
        )

        return partner

class PartnerProfileSerializer(serializers.ModelSerializer):

    phone = serializers.CharField(
        source="user.phone",
        read_only=True
    )

    email = serializers.EmailField(
        source="user.email",
        read_only=True
    )

    class Meta:
        model = PartnerProfile

        fields = [
            "id",
            "phone",
            "email",
            "first_name",
            "last_name",
            "experience_years",
            "bio",
            "verification_status",
            "aadhaar_verified",
            "aadhaar_last4",
            "aadhaar_reference_id",
            "verification_method",
            "verified_at",
            "approval_status",
            "rating",
            "total_jobs",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "phone",
            "email",
            "verification_status",
            "aadhaar_verified",
            "aadhaar_last4",
            "aadhaar_reference_id",
            "verification_method",
            "verified_at",
            "approval_status",
            "rating",
            "total_jobs",
            "created_at",
            "updated_at",
        ]


class PartnerAvailabilitySerializer(serializers.ModelSerializer):
    day_of_week = serializers.IntegerField(min_value=0, max_value=6)


    class Meta:
        model = PartnerAvailability

        fields = [
            "id",
            "day_of_week",
            "start_time",
            "end_time",
            "is_available",
        ]

        read_only_fields = [
            "id",
        ]

    def validate(self, attrs):
        start_time = attrs.get("start_time")
        end_time = attrs.get("end_time")

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError(
                "End time must be later than start time."
            )

        return attrs

class PartnerVerificationSerializer(serializers.ModelSerializer):

    class Meta:
        model = PartnerVerification

        fields = [
            "id",
            "submitted_at",
            "reviewed_at",
            "admin_notes",
            "rejection_reason",
        ]

        read_only_fields = [
            "id",
            "submitted_at",
            "reviewed_at",
            "admin_notes",
            "rejection_reason",
        ]

class PartnerKYCSubmissionSerializer(serializers.Serializer):

    aadhaar_last4 = serializers.CharField(
        min_length=4,
        max_length=4
    )

    aadhaar_reference_id = serializers.CharField(
        max_length=255
    )

    verification_method = serializers.CharField(
        max_length=50
    )

    def validate_aadhaar_last4(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "Aadhaar last 4 digits must contain only numbers."
            )

        return value

class AdminPartnerVerificationSerializer(serializers.Serializer):

    action = serializers.ChoiceField(
        choices=["VERIFY", "REJECT"]
    )

    admin_notes = serializers.CharField(
        required=False,
        allow_blank=True
    )

    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):

        if attrs["action"] == "REJECT":
            if not attrs.get("rejection_reason"):
                raise serializers.ValidationError({
                    "rejection_reason": "Rejection reason is required."
                })

        return attrs

class AdminPartnerApprovalSerializer(serializers.Serializer):

    action = serializers.ChoiceField(
        choices=["APPROVE", "REJECT"]
    )

    admin_notes = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):
        if attrs["action"] == "REJECT" and not attrs.get("admin_notes"):
            raise serializers.ValidationError({
                "admin_notes": "Reason is required when rejecting a partner."
            })

        return attrs

class PartnerServiceSerializer(serializers.ModelSerializer):

    service_name = serializers.CharField(
        source="service.name",
        read_only=True
    )

    class Meta:
        model = PartnerService

        fields = [
            "id",
            "service",
            "service_name",
            "is_active",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "service_name",
            "created_at",
        ]

class PartnerServiceAreaSerializer(serializers.ModelSerializer):

    class Meta:
        model = PartnerServiceArea

        fields = [
            "id",
            "locality",
            "city",
            "state",
            "pincode",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]

    def validate_pincode(self, value):
        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError(
                "Pincode must contain exactly 6 digits."
            )

        return value