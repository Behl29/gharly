from rest_framework import serializers
from .models import Service, ServiceDuration
class ServiceDurationSerializer(serializers.ModelSerializer):
    class Meta: model=ServiceDuration; fields='__all__'
class ServiceSerializer(serializers.ModelSerializer):
    durations=ServiceDurationSerializer(many=True,read_only=True)
    class Meta: model=Service; fields=['id','name','slug','description','image','durations']
