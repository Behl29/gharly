from rest_framework import generics
from .models import Payment
from .serializers import PaymentSerializer
class PaymentListView(generics.ListAPIView):
 serializer_class=PaymentSerializer
 def get_queryset(self): return Payment.objects.filter(booking__customer=self.request.user)
