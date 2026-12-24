from django.contrib import admin
from .models import PartnerProfile, PartnerVerification, PartnerAvailability
admin.site.register([PartnerProfile,PartnerVerification,PartnerAvailability])
