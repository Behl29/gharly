from django.db.models import Prefetch
from rest_framework import generics, permissions

from .models import Service, ServiceDuration
from .serializers import ServiceSerializer


class ServiceListView(generics.ListAPIView):
    queryset = Service.objects.filter(is_active=True, durations__is_active=True).distinct().order_by("id").prefetch_related(
        Prefetch("durations", queryset=ServiceDuration.objects.filter(is_active=True).order_by("price"))
    )
    serializer_class = ServiceSerializer
    permission_classes = [permissions.AllowAny]
