from django.db import models
from bookings.models import Booking
from partners.models import PartnerProfile
class Payment(models.Model):
    class Status(models.TextChoices): PENDING="PENDING","Pending"; PAID="PAID","Paid"; FAILED="FAILED","Failed"; REFUNDED="REFUNDED","Refunded"
    class Method(models.TextChoices): CASH="CASH","Cash"; UPI="UPI","UPI"; ONLINE="ONLINE","Online"
    booking=models.OneToOneField(Booking,on_delete=models.PROTECT,related_name="payment")
    amount=models.DecimalField(max_digits=10,decimal_places=2); method=models.CharField(max_length=20,choices=Method.choices)
    status=models.CharField(max_length=20,choices=Status.choices,default=Status.PENDING)
    transaction_id=models.CharField(max_length=150,blank=True); paid_at=models.DateTimeField(null=True,blank=True)
class PartnerPayout(models.Model):
    booking=models.OneToOneField(Booking,on_delete=models.PROTECT,related_name="payout")
    partner=models.ForeignKey(PartnerProfile,on_delete=models.PROTECT)
    amount=models.DecimalField(max_digits=10,decimal_places=2)
    status=models.CharField(max_length=20,default="PENDING"); paid_at=models.DateTimeField(null=True,blank=True)
