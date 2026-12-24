from django.urls import path

from .views import (
    OperationsView,
    BookingListCreateView,
    BookingAssignmentView,
    PartnerAssignmentActionView,
    PartnerStartJobView,
    PartnerCompleteJobView,
    CustomerBookingListView,
    CustomerBookingDetailView,
    CustomerBookingCancelView,
    CustomerBookingRescheduleView,
    PartnerMyJobsView,
    PartnerDashboardView
)

urlpatterns = [
    path("operations/", OperationsView.as_view()),
    path(
        "",
        BookingListCreateView.as_view(),
        name="booking-list-create"
    ),

    path(
        "<int:pk>/assign/",
        BookingAssignmentView.as_view(),
        name="booking-assign"
    ),

    path(
        "assignments/<int:pk>/action/",
        PartnerAssignmentActionView.as_view(),
        name="partner-assignment-action",
    ),

    path(
        "assignments/<int:pk>/start/",
        PartnerStartJobView.as_view(),
        name="partner-start-job",
    ),

    path(
        "assignments/<int:pk>/complete/",
        PartnerCompleteJobView.as_view(),
        name="partner-complete-job",
    ),

    path(
        "my-bookings/",
        CustomerBookingListView.as_view(),
        name="customer-bookings",
    ),

    path(
        "<int:pk>/",
        CustomerBookingDetailView.as_view(),
        name="customer-booking-detail",
    ),

    path(
        "<int:pk>/cancel/",
        CustomerBookingCancelView.as_view(),
        name="customer-booking-cancel",
    ),

    path(
        "<int:pk>/reschedule/",
        CustomerBookingRescheduleView.as_view(),
        name="customer-booking-reschedule",
    ),

    path(
        "partner/my-jobs/",
        PartnerMyJobsView.as_view(),
        name="partner-my-jobs",
    ),

    path(
        "partner/dashboard/",
        PartnerDashboardView.as_view(),
        name="partner-dashboard",
    ),
]
