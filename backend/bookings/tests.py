from io import StringIO
from datetime import timedelta

from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import User
from services.models import ServiceDuration
from .models import Booking


@override_settings(DEBUG=True)
class WorkflowTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_services", stdout=StringIO())
        call_command("demo")
        cls.customer = User.objects.get(role="CUSTOMER")
        cls.worker = User.objects.get(role="PARTNER")
        cls.admin = User.objects.get(role="ADMIN")
        cls.partner = cls.worker.partner_profile
        duration = ServiceDuration.objects.first()
        cls.slot = dict(service=duration.service_id, duration=duration.pk,
                        address=cls.customer.customer_profile.addresses.get().pk,
                        booking_date=str(timezone.localdate()+timedelta(days=2)), start_time="10:00")

    def request_as(self, user, path, data=None, method="post", expected=200):
        self.client.force_authenticate(user)
        response = getattr(self.client, method)("/api/v1/"+path, data, format="json")
        self.assertEqual(response.status_code, expected, response.data)
        return response.data

    def book(self):
        return self.request_as(self.customer, "bookings/", self.slot, expected=201)["id"]

    def assign(self, pk, expected=201):
        return self.request_as(self.admin, f"bookings/{pk}/assign/",
                               {"partner_id":self.partner.pk}, expected=expected)

    def test_complete_review_and_privacy(self):
        pk = self.book()
        assignment = self.assign(pk)["assignment_id"]
        path = f"bookings/assignments/{assignment}/"
        self.request_as(self.worker, path+"action/", {"action":"ACCEPT"}, "put")
        job = self.request_as(self.worker, "bookings/partner/my-jobs/", method="get")[0]
        self.assertNotIn("start_otp", job)
        self.assertNotIn("end_otp", job)
        self.request_as(self.worker, path+"start/", {"action":"START","otp":"000000"}, "put", 400)
        for action, field in [("START","start_otp"), ("COMPLETE","end_otp")]:
            booking = self.request_as(self.customer, f"bookings/{pk}/", method="get")
            self.request_as(self.worker, path+action.lower()+"/", {"action":action,"otp":booking[field]}, "put")
        self.assertEqual(Booking.objects.get(pk=pk).status, "COMPLETED")
        for expected in (201, 400):
            self.request_as(self.customer, "reviews/create/", {"booking":pk,"rating":5}, expected=expected)

    def test_overlap_and_cancellation(self):
        first, second = self.book(), self.book()
        self.assign(first)
        self.assign(second, 400)
        self.request_as(self.customer, f"bookings/{first}/cancel/", {}, "put")
        self.assign(second)

    def test_permissions_and_reschedule(self):
        pk = self.book()
        self.request_as(self.worker, "bookings/operations/", method="get", expected=403)
        self.request_as(self.worker, f"bookings/{pk}/", method="get", expected=404)
        self.assign(pk)
        result = self.request_as(self.customer, f"bookings/{pk}/reschedule/",
                                 {"new_date":self.slot["booking_date"],"new_start_time":"14:00"}, "put")
        self.assertEqual(result["status"], "PENDING")
        self.assertFalse(Booking.objects.get(pk=pk).assignments.filter(rejected_at=None).exists())
