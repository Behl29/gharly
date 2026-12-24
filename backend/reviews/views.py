from notifications.models import Notification
from notifications.services import create_notification
from django.db import transaction
from rest_framework import generics, permissions
from rest_framework.response import Response

from bookings.models import Booking
from .models import Review
from .serializers import ReviewSerializer
from partners.models import PartnerProfile


class CustomerCreateReviewView(generics.CreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        booking_id = request.data.get("booking")

        if not booking_id:
            return Response(
                {"error": "Booking ID is required."},
                status=400
            )

        try:
            booking = Booking.objects.select_related(
                "customer"
            ).get(
                id=booking_id,
                customer=request.user
            )
        except Booking.DoesNotExist:
            return Response(
                {"error": "Booking not found."},
                status=404
            )

        if booking.status != Booking.Status.COMPLETED:
            return Response(
                {"error": "Review can only be submitted for completed bookings."},
                status=400
            )

        if Review.objects.filter(booking=booking).exists():
            return Response(
                {"error": "A review already exists for this booking."},
                status=400
            )

        assignment = booking.assignments.filter(
            rejected_at__isnull=True
        ).select_related("partner").first()

        if not assignment:
            return Response(
                {"error": "No partner found for this booking."},
                status=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            review = Review.objects.create(
                booking=booking,
                customer=request.user,
                partner=assignment.partner,
                rating=serializer.validated_data["rating"],
                comment=serializer.validated_data.get("comment", ""),
            )

            create_notification(
                recipient=assignment.partner.user,
                notification_type=Notification.NotificationType.REVIEW_SUBMITTED,
                title="New Review Received",
                message=(
                    f"You received a {review.rating}-star review "
                    f"for booking {booking.booking_number}."
                ),
                booking=booking,
            )

            partner = assignment.partner

            reviews = Review.objects.filter(partner=partner)

            total_rating = sum(
                review.rating for review in reviews
            )

            partner.rating = total_rating / reviews.count()
            partner.save(update_fields=["rating", "updated_at"])

        return Response(
            {
                "message": "Review submitted successfully.",
                "review": ReviewSerializer(review).data,
            },
            status=201
        )

class PartnerReviewsView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        try:
            partner = self.request.user.partner_profile
        except PartnerProfile.DoesNotExist:
            return Review.objects.none()

        return Review.objects.filter(
            partner=partner
        ).select_related(
            "customer",
            "booking",
        ).order_by("-created_at")

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        total_reviews = queryset.count()

        if total_reviews:
            total_rating = sum(review.rating for review in queryset)
            average_rating = round(
                total_rating / total_reviews,
                2
            )
        else:
            average_rating = 0

        serializer = self.get_serializer(queryset, many=True)

        return Response({
            "average_rating": average_rating,
            "total_reviews": total_reviews,
            "reviews": serializer.data,
        })