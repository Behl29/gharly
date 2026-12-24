from django.core.management.base import BaseCommand
from services.models import Service, ServiceDuration


SERVICES = [
    {
        "name": "Sweeping + Mopping",
        "slug": "sweeping-mopping",
        "description": "Floor sweeping and mopping for your home.",
        "durations": [
            (1, 79),
            (2, 129),
        ],
    },
    {
        "name": "Dusting & Wiping",
        "slug": "dusting-wiping",
        "description": "Dusting and wiping of household surfaces.",
        "durations": [
            (1, 69),
            (2, 119),
        ],
    },
    {
        "name": "Dishwashing",
        "slug": "dishwashing",
        "description": "Utensil and dishwashing assistance.",
        "durations": [
            (1, 99),
            (2, 179),
        ],
    },
    {
        "name": "Kitchen Cleaning",
        "slug": "kitchen-cleaning",
        "description": "Basic kitchen cleaning and wiping.",
        "durations": [
            (1, 129),
            (2, 229),
        ],
    },
    {
        "name": "Bathroom Cleaning",
        "slug": "bathroom-cleaning",
        "description": "Basic bathroom cleaning.",
        "durations": [
            (1, 149),
            (2, 249),
        ],
    },
    {
        "name": "Laundry Help",
        "slug": "laundry-help",
        "description": "Laundry handling, folding and basic assistance.",
        "durations": [
            (1, 99),
            (2, 179),
        ],
    },
    {
        "name": "Ironing & Folding",
        "slug": "ironing-folding",
        "description": "Clothes folding and ironing assistance.",
        "durations": [
            (1, 99),
            (2, 179),
        ],
    },
    {
        "name": "Window Cleaning",
        "slug": "window-cleaning",
        "description": "Basic window and glass cleaning.",
        "durations": [
            (1, 129),
            (2, 229),
        ],
    },
    {
        "name": "Balcony Cleaning",
        "slug": "balcony-cleaning",
        "description": "Balcony sweeping and cleaning.",
        "durations": [
            (1, 99),
            (2, 179),
        ],
    },
    {
        "name": "Fan Cleaning",
        "slug": "fan-cleaning",
        "description": "Ceiling fan dusting and cleaning.",
        "durations": [
            (1, 79),
            (2, 149),
        ],
    },
    {
        "name": "Kitchen Prep",
        "slug": "kitchen-prep",
        "description": "Basic kitchen preparation assistance.",
        "durations": [
            (1, 129),
            (2, 229),
        ],
    },
    {
        "name": "Fridge Cleaning",
        "slug": "fridge-cleaning",
        "description": "Basic refrigerator cleaning.",
        "durations": [
            (1, 149),
            (2, 249),
        ],
    },
    {
        "name": "Packing / Unpacking",
        "slug": "packing-unpacking",
        "description": "Household packing and unpacking assistance.",
        "durations": [
            (1, 149),
            (2, 279),
        ],
    },
]


class Command(BaseCommand):
    help = "Seed Gharly services and pricing"

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true")

    def handle(self, *args, **options):
        if options["if_empty"] and Service.objects.exists():
            return
        for service_data in SERVICES:
            service_data = service_data.copy()
            durations = service_data.pop("durations")

            service, created = Service.objects.update_or_create(
                slug=service_data["slug"],
                defaults=service_data,
            )

            action = "Created" if created else "Updated"
            self.stdout.write(
                self.style.SUCCESS(
                    f"{action}: {service.name}"
                )
            )

            for duration_hours, price in durations:
                ServiceDuration.objects.update_or_create(
                    service=service,
                    duration_hours=duration_hours,
                    defaults={
                        "price": price,
                        "is_active": True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Gharly services and pricing seeded successfully."
            )
        )
