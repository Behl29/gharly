from django.urls import path

from .views import (
    RegisterView,
    LoginView,
    MeView,
    AddressListCreateView,
    SendOTPView,
    VerifyOTPView
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("me/", MeView.as_view(), name="me"),
    path("addresses/", AddressListCreateView.as_view(), name="addresses"),
    path("send-otp/", SendOTPView.as_view(), name="send-otp"),
    path("verify-otp/",VerifyOTPView.as_view(),name="verify-otp"),
]