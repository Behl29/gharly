from django.contrib import admin
from .models import User, CustomerProfile, Address
admin.site.register([User, CustomerProfile, Address])
