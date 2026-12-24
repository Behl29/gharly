from .serializers import JobSerializer
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from django.db import transaction


from .models import Booking , PartnerAssignment , BookingStatusHistory , Cancellation , Reschedule
from .serializers import BookingSerializer ,BookingAssignmentSerializer , PartnerAssignmentActionSerializer , PartnerJobActionSerializer , PartnerCompleteJobSerializer , BookingCancellationSerializer , BookingRescheduleSerializer
from partners.services import find_available_partners
from partners.models import PartnerProfile
from django.utils import timezone
from .services import generate_otp
from django.shortcuts import get_object_or_404
from notifications.services import create_notification
from notifications.models import Notification


class BookingListCreateView(generics.ListCreateAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Booking.objects
            .select_related(
                "service",
                "duration",
                "address",
            )
            .filter(customer=self.request.user)
            .order_by("-created_at")
        )

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

class BookingAssignmentView(generics.CreateAPIView):

    queryset = Booking.objects.all()
    serializer_class = BookingAssignmentSerializer
    permission_classes = [permissions.IsAdminUser]

    @transaction.atomic
    def create(self, request, *args, **kwargs):

        booking = get_object_or_404(
            Booking.objects.select_for_update(),
            pk=kwargs["pk"]
        )

        if booking.status not in [
            Booking.Status.PENDING,
            Booking.Status.NO_PARTNER,
        ]:
            return Response(
                {
                    "error": (
                        "This booking cannot be assigned "
                        "in its current status."
                    )
                },
                status=400
            )

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        partner = PartnerProfile.objects.select_for_update().get(
            id=serializer.validated_data["partner_id"]
        )

        # Check whether this partner is actually
        # available for this booking.
        eligible_partners = find_available_partners(
            booking
        )

        if not eligible_partners.filter(
            id=partner.id
        ).exists():

            return Response(
                {
                    "error": (
                        "This partner is not available "
                        "for this booking."
                    )
                },
                status=400
            )

        # Prevent duplicate assignment
        existing_assignment = PartnerAssignment.objects.filter(
            booking=booking,
            rejected_at__isnull=True
        ).first()

        if existing_assignment:
            return Response(
                {
                    "error": "This booking is already assigned."
                },
                status=400
            )
        with transaction.atomic():
            assignment = PartnerAssignment.objects.create(
                booking=booking,
                partner=partner,
                assigned_by=request.user,
            )

            old_status = booking.status

            booking.status = Booking.Status.ASSIGNED
            booking.save(
                update_fields=[
                    "status",
                    "updated_at"
                ]
            )
            BookingStatusHistory.objects.create(
                booking=booking,
                old_status=old_status,
                new_status=Booking.Status.ASSIGNED,
                changed_by=request.user,
                reason="Partner assigned by admin."
            )

            create_notification(
            recipient=partner.user,
            notification_type=Notification.NotificationType.PARTNER_ASSIGNED,
            title="New Booking Assigned",
            message=(
                f"You have been assigned booking "
                f"{booking.booking_number}."
            ),
            booking=booking,
            )

            return Response(
                {
                    "message": "Partner assigned successfully.",
                    "booking_id": booking.id,
                    "booking_number": booking.booking_number,
                    "partner_id": partner.id,
                    "partner_name": (
                        f"{partner.first_name} "
                        f"{partner.last_name}"
                    ).strip(),
                    "status": booking.status,
                    "assignment_id": assignment.id,
                },
                status=201
            )

class PartnerAssignmentActionView(generics.UpdateAPIView):
    queryset = PartnerAssignment.objects.select_related(
        "booking",
        "partner",
    )
    serializer_class = PartnerAssignmentActionSerializer
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        initial = self.get_object()
        Booking.objects.select_for_update().get(pk=initial.booking_id)
        assignment = self.get_object()
        if assignment.rejected_at is not None:
            return Response({"error": "Inactive assignment."}, status=400)

        # Only the assigned partner can accept/reject
        if assignment.partner.user != request.user:
            return Response(
                {"error": "You are not assigned to this booking."},
                status=403
            )

        booking = assignment.booking

        # Booking must still be assigned
        if booking.status != Booking.Status.ASSIGNED:
            return Response(
                {
                    "error": (
                        "This booking cannot be accepted/rejected "
                        "in its current status."
                    )
                },
                status=400
            )

        # Assignment must not already be rejected
        if assignment.rejected_at is not None:
            return Response(
                {"error": "This assignment has already been rejected."},
                status=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        action = serializer.validated_data["action"]

        # =========================
        # ACCEPT BOOKING
        # =========================
        if action == "ACCEPT":

            with transaction.atomic():

                assignment.accepted_at = timezone.now()
                assignment.save(
                    update_fields=["accepted_at"]
                )

                old_status = booking.status

                booking.status = Booking.Status.CONFIRMED

                # Generate START OTP
                booking.start_otp = generate_otp()

                booking.save(
                    update_fields=[
                        "status",
                        "start_otp",
                        "updated_at",
                    ]
                )

                BookingStatusHistory.objects.create(
                    booking=booking,
                    old_status=old_status,
                    new_status=Booking.Status.CONFIRMED,
                    changed_by=request.user,
                    reason="Partner accepted the booking."
                )

                create_notification(
                recipient=booking.customer,
                notification_type=Notification.NotificationType.BOOKING_ACCEPTED,
                title="Booking Confirmed",
                message=(
                    f"Your booking {booking.booking_number} "
                    "has been accepted by the partner."
                ),
                booking=booking,
                )

            return Response(
                {
                    "message": "Booking accepted successfully.",
                    "booking_id": booking.id,
                    "booking_number": booking.booking_number,
                    "assignment_id": assignment.id,
                    "status": booking.status,
                    "partner_id": assignment.partner.id,
                    "partner_name": (
                        f"{assignment.partner.first_name} "
                        f"{assignment.partner.last_name}"
                    ).strip(),
                },
                status=200
            )

        # =========================
        # REJECT BOOKING
        # =========================
        elif action == "REJECT":

            with transaction.atomic():

                assignment.rejected_at = timezone.now()

                assignment.rejection_reason = (
                    serializer.validated_data["rejection_reason"]
                )

                assignment.save(
                    update_fields=[
                        "rejected_at",
                        "rejection_reason",
                    ]
                )

                old_status = booking.status

                booking.status = Booking.Status.PENDING

                booking.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

                BookingStatusHistory.objects.create(
                    booking=booking,
                    old_status=old_status,
                    new_status=Booking.Status.PENDING,
                    changed_by=request.user,
                    reason=(
                        "Partner rejected booking: "
                        f"{assignment.rejection_reason}"
                    )
                )

                create_notification(
                    recipient=booking.customer,
                    notification_type=Notification.NotificationType.BOOKING_REJECTED,
                    title="Booking Rejected",
                    message=(
                        f"The partner could not accept your booking "
                        f"{booking.booking_number}. "
                        "We will try to assign another partner."
                    ),
                    booking=booking,
                )

            return Response(
                {
                    "message": "Booking rejected successfully.",
                    "booking_id": booking.id,
                    "booking_number": booking.booking_number,
                    "assignment_id": assignment.id,
                    "status": booking.status,
                    "rejection_reason": assignment.rejection_reason,
                },
                status=200
            )

class PartnerStartJobView(generics.UpdateAPIView):
    queryset = PartnerAssignment.objects.select_related(
        "booking",
        "partner"
    )
    serializer_class = PartnerJobActionSerializer
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        initial = self.get_object()
        Booking.objects.select_for_update().get(pk=initial.booking_id)
        assignment = self.get_object()
        if assignment.rejected_at is not None:
            return Response({"error": "Inactive assignment."}, status=400)

        # Only assigned partner can start the job
        if assignment.partner.user != request.user:
            return Response(
                {"error": "You are not assigned to this booking."},
                status=403
            )

        booking = assignment.booking

        # Booking must be CONFIRMED
        if booking.status != Booking.Status.CONFIRMED:
            return Response(
                {
                    "error": (
                        "This booking cannot be started "
                        "in its current status."
                    )
                },
                status=400
            )

        # Partner must have accepted the booking
        if assignment.accepted_at is None:
            return Response(
                {"error": "You must accept the booking first."},
                status=400
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Get OTP from request
        entered_otp = serializer.validated_data.get("otp")

        # OTP must exist
        if not booking.start_otp:
            return Response(
                {"error": "START OTP has not been generated."},
                status=400
            )

        # Verify OTP
        if entered_otp != booking.start_otp:
            return Response(
                {"error": "Invalid START OTP."},
                status=400
            )

        # =========================
        # START JOB
        # =========================

        with transaction.atomic():

            old_status = booking.status

            booking.status = Booking.Status.IN_PROGRESS

            booking.start_otp_verified_at = timezone.now()

            # Generate END OTP
            booking.end_otp = generate_otp()

            booking.save(
                update_fields=[
                    "status",
                    "start_otp_verified_at",
                    "end_otp",
                    "updated_at",
                ]
            )

            BookingStatusHistory.objects.create(
                booking=booking,
                old_status=old_status,
                new_status=Booking.Status.IN_PROGRESS,
                changed_by=request.user,
                reason="Partner verified START OTP and started the job."
            )

            create_notification(
                recipient=booking.customer,
                notification_type=Notification.NotificationType.JOB_STARTED,
                title="Job Started",
                message=(
                    f"Your booking {booking.booking_number} "
                    "has been started by the partner."
                ),
                booking=booking,
            )

        return Response(
            {
                "message": "START OTP verified. Job started successfully.",
                "booking_id": booking.id,
                "booking_number": booking.booking_number,
                "assignment_id": assignment.id,
                "status": booking.status,
                "started_at": booking.start_otp_verified_at,
            },
            status=200
        )

class PartnerCompleteJobView(generics.UpdateAPIView):

    queryset = PartnerAssignment.objects.select_related(
        "booking",
        "partner"
    )
    serializer_class = PartnerCompleteJobSerializer
    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        initial = self.get_object()
        Booking.objects.select_for_update().get(pk=initial.booking_id)
        assignment = self.get_object()
        if assignment.rejected_at is not None:
            return Response({"error": "Inactive assignment."}, status=400)

        # Only assigned partner can complete the job
        if assignment.partner.user != request.user:
            return Response(
                {
                    "error": (
                        "You are not assigned to this booking."
                    )
                },
                status=403
            )

        booking = assignment.booking

        # Booking must be IN_PROGRESS
        if booking.status != Booking.Status.IN_PROGRESS:
            return Response(
                {
                    "error": (
                        "This booking cannot be completed "
                        "in its current status."
                    )
                },
                status=400
            )

        # START OTP must have been verified
        if booking.start_otp_verified_at is None:
            return Response(
                {
                    "error": (
                        "START OTP must be verified "
                        "before completing the job."
                    )
                },
                status=400
            )

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        entered_otp = serializer.validated_data["otp"]

        # END OTP must exist
        if not booking.end_otp:
            return Response(
                {
                    "error": "END OTP has not been generated."
                },
                status=400
            )

        # Verify END OTP
        if entered_otp != booking.end_otp:
            return Response(
                {
                    "error": "Invalid END OTP."
                },
                status=400
            )

        # =========================
        # COMPLETE JOB
        # =========================

        with transaction.atomic():

            old_status = booking.status

            booking.status = Booking.Status.COMPLETED
            booking.end_otp_verified_at = timezone.now()

            booking.save(
                update_fields=[
                    "status",
                    "end_otp_verified_at",
                    "updated_at",
                ]
            )

            BookingStatusHistory.objects.create(
                booking=booking,
                old_status=old_status,
                new_status=Booking.Status.COMPLETED,
                changed_by=request.user,
                reason=(
                    "Partner verified END OTP "
                    "and completed the job."
                )
            )

            create_notification(
                recipient=booking.customer,
                notification_type=Notification.NotificationType.JOB_COMPLETED,
                title="Job Completed",
                message=(
                    f"Your booking {booking.booking_number} "
                    "has been completed successfully."
                ),
                booking=booking,
            )

            # Update partner total jobs
            partner = assignment.partner
            partner.total_jobs = partner.total_jobs + 1
            partner.save(
                update_fields=["total_jobs", "updated_at"]
            )

        return Response(
            {
                "message": (
                    "END OTP verified. "
                    "Job completed successfully."
                ),
                "booking_id": booking.id,
                "booking_number": booking.booking_number,
                "assignment_id": assignment.id,
                "status": booking.status,
                "completed_at": booking.end_otp_verified_at,
            },
            status=200
        )

class CustomerBookingListView(generics.ListAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "service",
            "duration",
            "address"
        ).order_by("-created_at")

class CustomerBookingDetailView(generics.RetrieveAPIView):
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "service",
            "duration",
            "address"
        )

class CustomerBookingCancelView(generics.UpdateAPIView):
    serializer_class = BookingCancellationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):

        booking = get_object_or_404(self.get_queryset().select_for_update(), pk=kwargs["pk"])

        cancellable_statuses = [
            Booking.Status.PENDING,
            Booking.Status.ASSIGNED,
            Booking.Status.CONFIRMED,
        ]

        if booking.status not in cancellable_statuses:
            return Response(
                {
                    "error": (
                        "This booking cannot be cancelled "
                        "in its current status."
                    )
                },
                status=400
            )

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(
            raise_exception=True
        )

        reason = serializer.validated_data.get(
            "reason",
            ""
        )

        assignment = booking.assignments.filter(
            rejected_at__isnull=True
            ).select_related("partner").first()

        with transaction.atomic():

            old_status = booking.status

            booking.status = Booking.Status.CANCELLED

            booking.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            Cancellation.objects.create(
                booking=booking,
                cancelled_by=request.user,
                reason=reason,
            )

            BookingStatusHistory.objects.create(
                booking=booking,
                old_status=old_status,
                new_status=Booking.Status.CANCELLED,
                changed_by=request.user,
                reason=(
                    f"Customer cancelled booking. "
                    f"Reason: {reason}"
                )
            )

            if assignment:
                create_notification(
                    recipient=assignment.partner.user,
                    notification_type=Notification.NotificationType.BOOKING_CANCELLED,
                    title="Booking Cancelled",
                    message=(
                        f"Booking {booking.booking_number} "
                        "has been cancelled by the customer."
                    ),
                    booking=booking,
                )

        return Response(
            {
                "message": "Booking cancelled successfully.",
                "booking_id": booking.id,
                "booking_number": booking.booking_number,
                "status": booking.status,
                "reason": reason,
            },
            status=200
        )
    
class CustomerBookingRescheduleView(generics.UpdateAPIView):
    serializer_class = BookingRescheduleSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Booking.objects.filter(
            customer=self.request.user
        ).select_related(
            "service",
            "duration",
            "address"
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        booking = get_object_or_404(self.get_queryset().select_for_update(), pk=kwargs["pk"])

        reschedulable_statuses = [
            Booking.Status.PENDING,
            Booking.Status.ASSIGNED,
            Booking.Status.CONFIRMED,
        ]

        if booking.status not in reschedulable_statuses:
            return Response(
                {
                    "error": (
                        "This booking cannot be rescheduled "
                        "in its current status."
                    )
                },
                status=400
            )

        # IMPORTANT:
        # Capture old values BEFORE changing the booking.
        old_date = booking.booking_date
        old_start_time = booking.start_time
        old_end_time = booking.end_time
        old_status = booking.status

        serializer = self.get_serializer(
            data=request.data,
            context={
                "booking": booking,
                "duration_hours": booking.duration.duration_hours,
            }
        )
        serializer.is_valid(raise_exception=True)

        new_date = serializer.validated_data["new_date"]
        new_start_time = serializer.validated_data["new_start_time"]
        new_end_time = serializer.validated_data["new_end_time"]

        # Check partner availability WITHOUT modifying booking object
        available_partners = find_available_partners(
            booking,
            booking_date=new_date,
            start_time=new_start_time,
            end_time=new_end_time,
        )

        if not available_partners.exists():
            return Response(
                {
                    "error": (
                        "No partner is available for the "
                        "new date and time."
                    )
                },
                status=400
            )

        with transaction.atomic():

            # Existing assignment is invalid for the new slot.
            current_assignment = PartnerAssignment.objects.filter(
                booking=booking,
                rejected_at__isnull=True
            ).select_related("partner").first()

            if current_assignment:
                current_assignment.rejected_at = timezone.now()
                current_assignment.rejection_reason = (
                    "Assignment invalidated due to booking reschedule."
                )
                current_assignment.save(
                    update_fields=[
                        "rejected_at",
                        "rejection_reason",
                    ]
                )
                create_notification(
                    recipient=current_assignment.partner.user,
                    notification_type=Notification.NotificationType.BOOKING_RESCHEDULED,
                    title="Booking Rescheduled",
                    message=(
                        f"Booking {booking.booking_number} has been "
                        "rescheduled by the customer."
                    ),
                    booking=booking,
                )

            # Update booking with new schedule
            booking.booking_date = new_date
            booking.start_time = new_start_time
            booking.end_time = new_end_time
            booking.status = Booking.Status.PENDING

            booking.save(
                update_fields=[
                    "booking_date",
                    "start_time",
                    "end_time",
                    "status",
                    "updated_at",
                ]
            )

            # Save reschedule history
            Reschedule.objects.create(
                booking=booking,
                old_date=old_date,
                old_start_time=old_start_time,
                new_date=new_date,
                new_start_time=new_start_time,
                changed_by=request.user,
            )

            # Save status history
            BookingStatusHistory.objects.create(
                booking=booking,
                old_status=old_status,
                new_status=Booking.Status.PENDING,
                changed_by=request.user,
                reason="Customer rescheduled booking.",
            )

        return Response(
            {
                "message": "Booking rescheduled successfully.",
                "booking_id": booking.id,
                "booking_number": booking.booking_number,
                "old_date": old_date,
                "old_start_time": old_start_time,
                "new_date": new_date,
                "new_start_time": new_start_time,
                "new_end_time": new_end_time,
                "status": booking.status,
            },
            status=200
        )
class PartnerMyJobsView(generics.ListAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        try:
            partner = self.request.user.partner_profile
        except PartnerProfile.DoesNotExist:
            return Booking.objects.none()

        return Booking.objects.filter(
            assignments__partner=partner,
            assignments__rejected_at__isnull=True,
        ).select_related(
            "customer",
            "service",
            "duration",
            "address",
        ).distinct().order_by(
            "booking_date",
            "start_time",
        )

class PartnerDashboardView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            partner = request.user.partner_profile
        except PartnerProfile.DoesNotExist:
            return Response(
                {"error": "Partner profile not found."},
                status=404
            )

        assignments = PartnerAssignment.objects.filter(
            partner=partner,
            rejected_at__isnull=True,
        ).select_related("booking")

        bookings = Booking.objects.filter(
            assignments__in=assignments
        ).distinct()

        today = timezone.localdate()

        total_jobs = bookings.count()

        completed_jobs = bookings.filter(
            status=Booking.Status.COMPLETED
        ).count()

        pending_jobs = bookings.filter(
            status__in=[
                Booking.Status.ASSIGNED,
                Booking.Status.CONFIRMED,
            ]
        ).count()

        cancelled_jobs = bookings.filter(
            status=Booking.Status.CANCELLED
        ).count()

        upcoming_jobs = bookings.filter(
            booking_date__gt=today,
            status__in=[
                Booking.Status.ASSIGNED,
                Booking.Status.CONFIRMED,
            ]
        ).count()

        today_jobs = bookings.filter(
            booking_date=today
        ).exclude(
            status=Booking.Status.CANCELLED
        ).count()

        return Response({
            "total_jobs": total_jobs,
            "completed_jobs": completed_jobs,
            "pending_jobs": pending_jobs,
            "cancelled_jobs": cancelled_jobs,
            "upcoming_jobs": upcoming_jobs,
            "today_jobs": today_jobs,
        })

class OperationsView(generics.GenericAPIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        rows = []
        for b in Booking.objects.select_related("service", "address").order_by("-created_at"):
            eligible = []
            if b.status in (Booking.Status.PENDING, Booking.Status.NO_PARTNER):
                eligible = list(find_available_partners(b).values("id", "first_name"))
            rows.append(dict(id=b.id, number=b.booking_number, service=b.service.name,
                             date=b.booking_date, time=b.start_time, status=b.status,
                             area=b.address.pincode, eligible=eligible))
        return Response({"bookings": rows, "partners": PartnerProfile.objects.values(
            "id", "first_name", "last_name", "verification_status", "approval_status",
            "aadhaar_reference_id", "aadhaar_last4")})
