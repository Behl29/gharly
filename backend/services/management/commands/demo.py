from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from accounts.models import User, CustomerProfile, Address
from partners.models import PartnerProfile, PartnerAvailability, PartnerService, PartnerServiceArea
from services.models import Service


class Command(BaseCommand):
    help = "Create fictional local users for the booking walkthrough"

    @transaction.atomic
    def handle(self, **options):
        if not settings.DEBUG or settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3":
            raise CommandError("Demo requires local SQLite and DEBUG")
        for digit, role in enumerate(["CUSTOMER", "PARTNER", "ADMIN"], 1):
            phone = "900000000" + str(digit)
            if User.objects.filter(phone=phone).exists():
                continue
            user = User.objects.create_user(phone, "LocalDemo42!", role=role, is_staff=role=="ADMIN")
            if role == "CUSTOMER":
                customer = CustomerProfile.objects.create(user=user, first_name="Aditi")
                Address.objects.create(customer=customer, house_no="12", locality="Sector 2", pincode="124507")
            if role == "PARTNER":
                partner = PartnerProfile.objects.create(user=user, first_name="Dev", verification_status="VERIFIED",
                                                        approval_status="APPROVED", aadhaar_verified=True)
                PartnerServiceArea.objects.create(partner=partner, locality="Sector 2", pincode="124507")
                for service in Service.objects.all():
                    PartnerService.objects.create(partner=partner, service=service)
                for day in range(7):
                    PartnerAvailability.objects.create(partner=partner, day_of_week=day, start_time="07:00", end_time="21:00")
