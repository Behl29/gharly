from django.urls import path
from .views import CustomerCreateReviewView , PartnerReviewsView

urlpatterns = [
    path(
        "create/",
        CustomerCreateReviewView.as_view(),
        name="customer-create-review",
    ),
    path(
        "partner/",
        PartnerReviewsView.as_view(),
        name="partner-reviews",
    ),
]