from django.conf import settings
from django.db import models


class Notification(models.Model):

    class NotificationType(models.TextChoices):
        BOOKING_CREATED = "BOOKING_CREATED", "Booking Created"
        PARTNER_ASSIGNED = "PARTNER_ASSIGNED", "Partner Assigned"
        BOOKING_ACCEPTED = "BOOKING_ACCEPTED", "Booking Accepted"
        BOOKING_REJECTED = "BOOKING_REJECTED", "Booking Rejected"
        JOB_STARTED = "JOB_STARTED", "Job Started"
        JOB_COMPLETED = "JOB_COMPLETED", "Job Completed"
        BOOKING_CANCELLED = "BOOKING_CANCELLED", "Booking Cancelled"
        BOOKING_RESCHEDULED = "BOOKING_RESCHEDULED", "Booking Rescheduled"
        REVIEW_SUBMITTED = "REVIEW_SUBMITTED", "Review Submitted"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NotificationType.choices,
    )

    title = models.CharField(max_length=255)

    message = models.TextField()

    booking = models.ForeignKey(
        "bookings.Booking",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient} - {self.title}"