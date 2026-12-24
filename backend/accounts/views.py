from django.db import transaction
from rest_framework.exceptions import PermissionDenied
from .serializers import ProfileEditSerializer
from django.conf import settings
import secrets
from datetime import timedelta
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, Address , LoginOTP
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserSerializer,
    AddressSerializer,
    SendOTPSerializer,
    VerifyOTPSerializer,
)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response(
            {
                "message": "Customer registered successfully.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )

class SendOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):

        serializer = SendOTPSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        phone = serializer.validated_data["phone"]
        if not settings.DEBUG:
            return Response({"error": "SMS provider is not configured."}, status=503)

        # Check user exists (any role)
        try:
            User.objects.get(phone=phone)
        except User.DoesNotExist:
            return Response(
                {"error": "No account found with this phone number."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Generate 6 digit OTP
        otp = str(
            secrets.randbelow(900000) + 100000
        )

        expires_at = (
            timezone.now()
            + timedelta(minutes=5)
        )

        # Invalidate previous OTPs
        LoginOTP.objects.filter(
            phone=phone,
            is_verified=False,
        ).update(
            is_verified=True
        )

        # Create new OTP
        login_otp = LoginOTP.objects.create(
            phone=phone,
            otp=otp,
            expires_at=expires_at,
        )

        return Response(
            {
                "message": (
                    "OTP sent successfully."
                ),

                # DEVELOPMENT ONLY
                "otp": otp,

                "expires_in": 300,
            },
            status=status.HTTP_200_OK,
        )

class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):

        serializer = VerifyOTPSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        phone = serializer.validated_data["phone"]
        if not settings.DEBUG:
            return Response({"error": "SMS provider is not configured."}, status=503)
        otp = serializer.validated_data["otp"]

        try:
            login_otp = LoginOTP.objects.filter(
                phone=phone,
                is_verified=False,
            ).latest("created_at")

        except LoginOTP.DoesNotExist:
            return Response(
                {
                    "error": "OTP not found. Please request a new OTP."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check expiry
        if timezone.now() > login_otp.expires_at:
            return Response(
                {
                    "error": "OTP has expired. Please request a new OTP."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check OTP
        if login_otp.otp != otp:
            return Response(
                {
                    "error": "Invalid OTP."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            return Response(
                {"error": "Account not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not user.is_active:
            return Response(
                {
                    "error": "This account is disabled."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Mark OTP as used
        login_otp.is_verified = True
        login_otp.save(
            update_fields=["is_verified"]
        )

        # Generate JWT
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "message": "OTP verified successfully.",
                "user": UserSerializer(user).data,
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )
    
class LoginView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK
        )


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


    @transaction.atomic
    def patch(self, request):
        if request.user.role != User.Role.CUSTOMER:
            raise PermissionDenied("Customer profile required.")
        form = ProfileEditSerializer(data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        if "email" in data:
            request.user.email = data.pop("email")
            request.user.save(update_fields=["email", "updated_at"])
        profile = request.user.customer_profile
        for field, value in data.items():
            setattr(profile, field, value)
        profile.save()
        return Response(UserSerializer(request.user).data)


class AddressListCreateView(generics.ListCreateAPIView):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(
            customer__user=self.request.user
        ).order_by("-created_at")

    def perform_create(self, serializer):
        if self.request.user.role != User.Role.CUSTOMER:
            raise PermissionDenied("Customer account required.")
        serializer.save(
            customer=self.request.user.customer_profile
        )