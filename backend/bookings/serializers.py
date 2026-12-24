from datetime import datetime, timedelta

from django.utils import timezone
from rest_framework import serializers

from accounts.models import Address
from services.models import Service, ServiceDuration

from .models import Booking , PartnerAssignment
from partners.models import PartnerProfile



class BookingSerializer(serializers.ModelSerializer):
    booking_number = serializers.ReadOnlyField()
    price = serializers.ReadOnlyField()
    end_time = serializers.ReadOnlyField()
    status = serializers.ReadOnlyField()
    service_name = serializers.CharField(source='service.name', read_only=True)
    duration_hours = serializers.IntegerField(source='duration.duration_hours', read_only=True)

    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_number",
            "customer",
            "service",
            "service_name",
            "duration",
            "duration_hours",
            "address",
            "booking_date",
            "start_time",
            "end_time",
            "price",
            "status",
            "customer_notes",
            "start_otp",
            "end_otp",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "customer",
            "booking_number",
            "end_time",
            "price",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        request = self.context["request"]
        customer = request.user

        service = attrs.get("service")
        duration = attrs.get("duration")
        address = attrs.get("address")
        booking_date = attrs.get("booking_date")
        start_time = attrs.get("start_time")

        # Service validation
        if not service.is_active:
            raise serializers.ValidationError(
                {"service": "This service is currently unavailable."}
            )

        # Duration must belong to selected service
        if duration.service_id != service.id:
            raise serializers.ValidationError(
                {"duration": "Selected duration is not valid for this service."}
            )

        if not duration.is_active:
            raise serializers.ValidationError(
                {"duration": "This duration option is currently unavailable."}
            )

        # Address must belong to logged-in customer
        if address.customer.user_id != customer.id:
            raise serializers.ValidationError(
                {"address": "You can only use your own saved address."}
            )

        # Date cannot be in the past
        today = timezone.localdate()

        if booking_date < today or (booking_date == today and start_time <= timezone.localtime().time()):
            raise serializers.ValidationError(
                {"booking_date": "Choose a future date and time."}
            )

        # Calculate end time
        start_datetime = datetime.combine(
            booking_date,
            start_time
        )

        end_datetime = start_datetime + timedelta(
            hours=duration.duration_hours
        )

        # Keep bookings within the same day
        if end_datetime.date() != booking_date:
            raise serializers.ValidationError(
                {
                    "start_time": (
                        "This booking would extend into the next day. "
                        "Please select an earlier time."
                    )
                }
            )

        attrs["_calculated_end_time"] = end_datetime.time()
        attrs["_calculated_price"] = duration.price

        return attrs

    def create(self, validated_data):
        end_time = validated_data.pop("_calculated_end_time")
        price = validated_data.pop("_calculated_price")

        booking = Booking.objects.create(
            end_time=end_time,
            price=price,
            **validated_data
        )

        return booking

class BookingAssignmentSerializer(serializers.Serializer):
    partner_id = serializers.IntegerField()

    def validate_partner_id(self, value):
        try:
            partner = PartnerProfile.objects.get(id=value)
        except PartnerProfile.DoesNotExist:
            raise serializers.ValidationError(
                "Partner does not exist."
            )

        if partner.verification_status != PartnerProfile.VerificationStatus.VERIFIED:
            raise serializers.ValidationError(
                "Partner KYC is not verified."
            )

        if partner.approval_status != PartnerProfile.ApprovalStatus.APPROVED:
            raise serializers.ValidationError(
                "Partner is not approved."
            )

        return value

class PartnerAssignmentActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["ACCEPT", "REJECT"]
    )
    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate(self, attrs):
        if attrs["action"] == "REJECT" and not attrs.get("rejection_reason"):
            raise serializers.ValidationError({
                "rejection_reason": "Rejection reason is required."
            })

        return attrs

class PartnerJobActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["START"]
    )

    otp = serializers.CharField(
        min_length=6,
        max_length=6,
        write_only=True
    )

    def validate_otp(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "OTP must contain only numbers."
            )

        return value

class PartnerCompleteJobSerializer(serializers.Serializer):
    action = serializers.ChoiceField(
        choices=["COMPLETE"]
    )

    otp = serializers.CharField(
        min_length=6,
        max_length=6,
        write_only=True
    )

    def validate_otp(self, value):
        if not value.isdigit():
            raise serializers.ValidationError(
                "OTP must contain only numbers."
            )

        return value

class BookingCancellationSerializer(serializers.Serializer):
    reason = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500
    )

class BookingRescheduleSerializer(serializers.Serializer):
    new_date = serializers.DateField()
    new_start_time = serializers.TimeField()

    def validate(self, attrs):
        new_date = attrs["new_date"]
        new_start_time = attrs["new_start_time"]

        booking = self.context.get("booking")

        if datetime.combine(new_date, new_start_time) <= timezone.localtime().replace(tzinfo=None):
            raise serializers.ValidationError(
                "Choose a future date and time."
            )

        if booking:
            if (
                new_date == booking.booking_date
                and new_start_time == booking.start_time
            ):
                raise serializers.ValidationError(
                    "New date and time must be different from the current booking."
                )

        duration_hours = self.context.get("duration_hours", 1)

        new_end_time = (
            datetime.combine(new_date, new_start_time)
            + timedelta(hours=duration_hours)
        ).time()

        if new_end_time <= new_start_time:
            raise serializers.ValidationError("Booking must finish on the same day.")
        attrs["new_end_time"] = new_end_time

        return attrs

class JobSerializer(BookingSerializer):
    assignment_id = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()

    class Meta(BookingSerializer.Meta):
        fields = [field for field in BookingSerializer.Meta.fields
                  if field not in ("start_otp", "end_otp")] + ["assignment_id", "location"]

    def get_assignment_id(self, obj):
        return obj.assignments.get(rejected_at__isnull=True).pk

    def get_location(self, obj):
        a = obj.address
        return ", ".join(filter(None, [a.house_no, a.street, a.locality, a.city, a.pincode]))
