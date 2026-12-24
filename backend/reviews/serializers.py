from rest_framework import serializers
from .models import Review


class ReviewSerializer(serializers.ModelSerializer):
    customer_name = serializers.SerializerMethodField()
    partner_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            "id",
            "booking",
            "customer",
            "customer_name",
            "partner",
            "partner_name",
            "rating",
            "comment",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "customer",
            "customer_name",
            "partner",
            "partner_name",
            "created_at",
        ]

    def get_customer_name(self, obj):
        user = obj.customer

        first_name = getattr(user, "first_name", "")
        last_name = getattr(user, "last_name", "")

        name = f"{first_name} {last_name}".strip()

        if name:
            return name

        return getattr(user, "phone", str(user))

    def get_partner_name(self, obj):
        return f"{obj.partner.first_name} {obj.partner.last_name}".strip()

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError(
                "Rating must be between 1 and 5."
            )
        return value