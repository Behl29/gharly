from django.conf import settings
from django.db import models
from bookings.models import Booking
from partners.models import PartnerProfile
class Review(models.Model):
    booking=models.OneToOneField(Booking,on_delete=models.PROTECT,related_name="review")
    customer=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    partner=models.ForeignKey(PartnerProfile,on_delete=models.PROTECT,related_name="reviews")
    rating=models.PositiveSmallIntegerField()
    comment=models.TextField(blank=True)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: constraints=[models.CheckConstraint(condition=models.Q(rating__gte=1,rating__lte=5),name="review_rating_1_5")]
