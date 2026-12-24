from django.urls import path

from .views import (
    PartnerRegistrationView,
    PartnerProfileView,
    AvailabilityView,
    PartnerKYCView,
    AdminPartnerVerificationView,
    AdminPartnerApprovalView,
    PartnerServiceView,
    PartnerServiceAreaView,
)

urlpatterns = [
    path(
        "register/",
        PartnerRegistrationView.as_view(),
        name="partner-register"
    ),

    path(
        "me/",
        PartnerProfileView.as_view(),
        name="partner-me"
    ),

    path(
        "availability/",
        AvailabilityView.as_view(),
        name="partner-availability"
    ),

    path(
        "kyc/",
        PartnerKYCView.as_view(),
        name="partner-kyc"
    ),

    path(
        "admin/<int:pk>/verify/",
        AdminPartnerVerificationView.as_view(),
        name="admin-partner-verification"
    ),

    path(
        "admin/<int:pk>/approval/",
        AdminPartnerApprovalView.as_view(),
        name="admin-partner-approval"
    ),

    path(
        "services/",
        PartnerServiceView.as_view(),
        name="partner-services"
    ),

    path(
        "service-areas/",
        PartnerServiceAreaView.as_view(),
        name="partner-service-areas"
    ),
]