from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, CustomerProfile, Address


class UserSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(
        source="customer_profile.first_name",
        read_only=True
    )
    last_name = serializers.CharField(
        source="customer_profile.last_name",
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "phone",
            "email",
            "role",
            "is_verified",
            "first_name",
            "last_name",
        ]


class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ["id", "first_name", "last_name"]


class AddressSerializer(serializers.ModelSerializer):
    house_number = serializers.CharField(source='house_no')
    
    class Meta:
        model = Address
        fields = ["id", "house_number", "street", "locality", "city", "pincode", "landmark", "created_at"]
        read_only_fields = ["customer", "created_at"]


class RegisterSerializer(serializers.ModelSerializer):
    def validate_phone(self, value):
        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError("Enter a 10 digit phone number.")
        return value

    first_name = serializers.CharField(write_only=True)
    last_name = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True
    )
    password = serializers.CharField(
        write_only=True,
        min_length=6
    )

    class Meta:
        model = User
        fields = [
            "phone",
            "email",
            "first_name",
            "last_name",
            "password",
        ]

    def create(self, validated_data):
        first_name = validated_data.pop("first_name")
        last_name = validated_data.pop("last_name", "")
        password = validated_data.pop("password")

        user = User.objects.create_user(
            password=password,
            role=User.Role.CUSTOMER,
            **validated_data
        )

        CustomerProfile.objects.create(
            user=user,
            first_name=first_name,
            last_name=last_name
        )

        return user


class LoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        phone = attrs.get("phone")
        password = attrs.get("password")

        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"detail": "Invalid phone number or password."}
            )

        if not user.check_password(password):
            raise serializers.ValidationError(
                {"detail": "Invalid phone number or password."}
            )

        if not user.is_active:
            raise serializers.ValidationError(
                {"detail": "This account is disabled."}
            )

        refresh = RefreshToken.for_user(user)

        return {
            "user": UserSerializer(user).data,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }

class SendOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)

    def validate_phone(self, value):
        value = value.strip()

        if not value.isdigit():
            raise serializers.ValidationError(
                "Phone number must contain only digits."
            )

        if len(value) != 10:
            raise serializers.ValidationError(
                "Phone number must contain exactly 10 digits."
            )

        return value

class VerifyOTPSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=15)
    otp = serializers.CharField(max_length=6)

    def validate_phone(self, value):
        value = value.strip()

        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError(
                "Phone number must contain exactly 10 digits."
            )

        return value

    def validate_otp(self, value):
        value = value.strip()

        if not value.isdigit() or len(value) != 6:
            raise serializers.ValidationError(
                "OTP must contain exactly 6 digits."
            )

        return value

class ProfileEditSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, allow_blank=True)
    email = serializers.EmailField(allow_blank=True)
