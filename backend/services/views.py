from rest_framework import generics,permissions
from .models import Service
from .serializers import ServiceSerializer
class ServiceListView(generics.ListAPIView):
    queryset=Service.objects.filter(is_active=True).prefetch_related('durations'); serializer_class=ServiceSerializer; permission_classes=[permissions.AllowAny]
