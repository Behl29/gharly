import os
from django.core.management.base import BaseCommand
from accounts.models import User


class Command(BaseCommand):
    help = "Create the hosting dashboard operator on first deploy"

    def handle(self, **options):
        password = os.environ["GHARLY_STAFF_PASSWORD"]
        if len(password) < 24:
            raise ValueError("Set a randomly generated staff password")
        if not User.objects.filter(phone="9000000003").exists():
            User.objects.create_user("9000000003", password, role=User.Role.ADMIN, is_staff=True)
