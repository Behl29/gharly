from django.conf import settings
from django.db import models
from django.utils import timezone

class PartnerProfile(models.Model):

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    class ApprovalStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="partner_profile"
    )

    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)

    experience_years = models.PositiveSmallIntegerField(default=0)
    bio = models.TextField(blank=True)

    # KYC
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING
    )

    aadhaar_verified = models.BooleanField(default=False)

    # We don't store the full Aadhaar number
    aadhaar_last4 = models.CharField(
        max_length=4,
        blank=True
    )

    aadhaar_reference_id = models.CharField(
        max_length=255,
        blank=True
    )

    verification_method = models.CharField(
        max_length=50,
        blank=True
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Gharly's own approval
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )

    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0
    )

    total_jobs = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip()


class PartnerVerification(models.Model):

    partner = models.OneToOneField(
        PartnerProfile,
        on_delete=models.CASCADE,
        related_name="verification"
    )

    submitted_at = models.DateTimeField(default=timezone.now)

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="partner_verifications_reviewed"
    )

    admin_notes = models.TextField(blank=True)

    rejection_reason = models.TextField(blank=True)

    def __str__(self):
        return f"Verification - {self.partner}"


class PartnerAvailability(models.Model):

    partner = models.ForeignKey(
        PartnerProfile,
        on_delete=models.CASCADE,
        related_name="availability"
    )

    day_of_week = models.PositiveSmallIntegerField(default=0)  # 0=Monday, 6=Sunday

    start_time = models.TimeField()
    end_time = models.TimeField()

    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["day_of_week", "start_time"]

    def __str__(self):
        return (
            f"{self.partner} - "
            f"{self.start_time} to {self.end_time}"
        )

class PartnerService(models.Model):
    partner = models.ForeignKey(
        PartnerProfile,
        on_delete=models.CASCADE,
        related_name="services"
    )

    service = models.ForeignKey(
        "services.Service",
        on_delete=models.CASCADE,
        related_name="partner_services"
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["partner", "service"],
                name="unique_partner_service"
            )
        ]
        ordering = ["service__name"]

    def __str__(self):
        return f"{self.partner.first_name} - {self.service.name}"

class PartnerServiceArea(models.Model):
    partner = models.ForeignKey(
        PartnerProfile,
        on_delete=models.CASCADE,
        related_name="service_areas"
    )

    locality = models.CharField(max_length=150)
    city = models.CharField(max_length=100, default="Bahadurgarh")
    state = models.CharField(max_length=100, default="Haryana")
    pincode = models.CharField(max_length=6)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["partner", "locality", "pincode"],
                name="unique_partner_service_area"
            )
        ]
        ordering = ["city", "locality"]

    def __str__(self):
        return f"{self.partner.first_name} - {self.locality}, {self.city}"