from django.contrib import admin
from .models import Service, ServiceDuration
admin.site.register([Service, ServiceDuration])
