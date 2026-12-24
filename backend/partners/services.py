from datetime import datetime

from django.db.models import Q

from partners.models import (
    PartnerProfile,
    PartnerService,
    PartnerServiceArea,
    PartnerAvailability,
)
def find_available_partners(
    booking,
    booking_date=None,
    start_time=None,
    end_time=None,
):
    booking_date = booking_date or booking.booking_date
    booking_time = start_time or booking.start_time
    booking_end_time = end_time or booking.end_time

    day_of_week = booking_date.weekday()

    partners = PartnerProfile.objects.filter(
        verification_status=PartnerProfile.VerificationStatus.VERIFIED,
        approval_status=PartnerProfile.ApprovalStatus.APPROVED,
        services__service=booking.service,
        services__is_active=True,
        service_areas__is_active=True,
        service_areas__city__iexact=booking.address.city,
        service_areas__pincode=booking.address.pincode,
        availability__day_of_week=day_of_week,
        availability__is_available=True,
        availability__start_time__lte=booking_time,
        availability__end_time__gte=booking_end_time,
    ).distinct()

    from bookings.models import PartnerAssignment
    busy = PartnerAssignment.objects.filter(
        rejected_at__isnull=True, booking__booking_date=booking_date,
        booking__status__in=["ASSIGNED", "CONFIRMED", "IN_PROGRESS"],
        booking__start_time__lt=booking_end_time, booking__end_time__gt=booking_time,
    ).exclude(booking=booking).values("partner_id")
    return partners.filter(user__is_active=True).exclude(pk__in=busy)
