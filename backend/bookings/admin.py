from django.contrib import admin
from .models import Booking, BookingStatusHistory, PartnerAssignment, Cancellation, Reschedule
admin.site.register([Booking,BookingStatusHistory,PartnerAssignment,Cancellation,Reschedule])
