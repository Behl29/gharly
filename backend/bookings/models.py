from django.conf import settings
from django.db import models
from services.models import Service, ServiceDuration
from accounts.models import Address
from partners.models import PartnerProfile

class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING="PENDING","Pending"; ASSIGNED="ASSIGNED","Assigned"; CONFIRMED="CONFIRMED","Confirmed"
        IN_PROGRESS="IN_PROGRESS","In progress"; COMPLETED="COMPLETED","Completed"; CANCELLED="CANCELLED","Cancelled"
        NO_PARTNER="NO_PARTNER_AVAILABLE","No partner available"; RESCHEDULED="RESCHEDULED","Rescheduled"
    booking_number=models.CharField(max_length=20,unique=True,editable=False)
    customer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="bookings")
    service=models.ForeignKey(Service,on_delete=models.PROTECT)
    start_otp = models.CharField(max_length=6,blank=True,editable=False,)
    start_otp_verified_at = models.DateTimeField(null=True,blank=True,)
    end_otp = models.CharField(max_length=6,blank=True,editable=False,)
    end_otp_verified_at = models.DateTimeField(null=True,blank=True,)
    duration=models.ForeignKey(ServiceDuration,on_delete=models.PROTECT)
    address=models.ForeignKey(Address,on_delete=models.PROTECT)
    booking_date=models.DateField(); start_time=models.TimeField(); end_time=models.TimeField()
    price=models.DecimalField(max_digits=10,decimal_places=2)
    status=models.CharField(max_length=30,choices=Status.choices,default=Status.PENDING)
    customer_notes=models.TextField(blank=True); 
    created_at=models.DateTimeField(auto_now_add=True); 
    updated_at=models.DateTimeField(auto_now=True)
    def save(self,*args,**kwargs):
        if not self.booking_number:
            import uuid; self.booking_number=f"GH{uuid.uuid4().hex[:8].upper()}"
        super().save(*args,**kwargs)
    def __str__(self): return self.booking_number

class BookingStatusHistory(models.Model):
    booking=models.ForeignKey(Booking,on_delete=models.CASCADE,related_name="status_history")
    old_status=models.CharField(max_length=30,blank=True); new_status=models.CharField(max_length=30)
    changed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,null=True,blank=True)
    reason=models.TextField(blank=True); created_at=models.DateTimeField(auto_now_add=True)

class PartnerAssignment(models.Model):
    booking=models.ForeignKey(Booking,on_delete=models.CASCADE,related_name="assignments")
    partner=models.ForeignKey(PartnerProfile,on_delete=models.PROTECT)
    assigned_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="assigned_bookings")
    assigned_at=models.DateTimeField(auto_now_add=True); accepted_at=models.DateTimeField(null=True,blank=True)
    rejected_at=models.DateTimeField(null=True,blank=True); rejection_reason=models.TextField(blank=True)

class Cancellation(models.Model):
    booking=models.OneToOneField(Booking,on_delete=models.CASCADE,related_name="cancellation")
    cancelled_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    reason=models.TextField(blank=True); created_at=models.DateTimeField(auto_now_add=True)

class Reschedule(models.Model):
    booking=models.ForeignKey(Booking,on_delete=models.CASCADE,related_name="reschedules")
    old_date=models.DateField(); old_start_time=models.TimeField()
    new_date=models.DateField(); new_start_time=models.TimeField()
    changed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at=models.DateTimeField(auto_now_add=True)
