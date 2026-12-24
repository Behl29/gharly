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

    def test_partner_setup_and_access(self):
        for url in ["partners/me/", "partners/availability/", "partners/kyc/", "partners/services/", "partners/service-areas/"]:
            self.request_as(self.customer, url, method="get", expected=403)
        self.request_as(self.worker, "accounts/addresses/", dict(house_number="1",locality="West",pincode="124507"),expected=403)
        self.request_as(self.worker, "partners/availability/", dict(day_of_week=7,start_time="09:00",end_time="12:00"),expected=400)
        for _ in range(2):
            self.request_as(self.worker, "partners/services/", {"service":self.slot["service"]}, expected=201)
            self.request_as(self.worker, "partners/service-areas/", dict(locality="Park", pincode="124508"),expected=201)
        self.assertEqual(self.partner.service_areas.filter(pincode="124508").count(),1)

    def test_profile_changes_persist(self):
        self.request_as(self.customer,"accounts/me/",dict(first_name="Test",email="test@example.org",role="ADMIN"),"patch")
        self.customer.refresh_from_db()
        profile = self.request_as(self.customer,"accounts/me/",method="get")
        self.assertEqual(profile["role"],"CUSTOMER")
        self.assertEqual(profile["first_name"],"Test")
        self.assertEqual(profile["email"],"test@example.org")

    def test_registration_jwt_and_otp(self):
        data = dict(first_name="Test", phone="9000000042", password="TestPassword!")
        self.request_as(None, "accounts/register/", data,expected=201)
        self.request_as(None, "accounts/register/", data,expected=400)
        auth = self.request_as(None, "accounts/login/", data)
        self.assertIn("access", self.request_as(None,"token/refresh/",dict(refresh=auth["refresh"])))
        phone = dict(phone=data["phone"])
        otp = self.request_as(None,"accounts/send-otp/",phone)["otp"]
        self.request_as(None,"accounts/verify-otp/",dict(**phone,otp=otp))
        self.request_as(None,"accounts/verify-otp/",dict(**phone,otp=otp),expected=400)
        with self.settings(DEBUG=False):
            self.request_as(None,"accounts/send-otp/",phone,expected=503)

    def test_reject_reassign_and_read_notifications(self):
        pk = self.book()
        aid = self.assign(pk)["assignment_id"]
        url = f"bookings/assignments/{aid}/action/"
        self.request_as(self.worker,url,dict(action="REJECT",rejection_reason="Unavailable"),"put")
        self.assign(pk)
        self.request_as(self.worker,url,dict(action="ACCEPT"),"put",400)
        n = self.request_as(self.worker,"notifications/",method="get")[0]
        self.request_as(self.customer,f'notifications/{n["id"]}/read/',{},"patch",404)
        self.request_as(self.worker,"notifications/mark-all-read/",{},"patch")
        self.assertEqual(self.request_as(self.worker,"notifications/unread-count/",method="get")["unread_count"],0)

    def test_catalog_and_time_validation(self):
        ServiceDuration.objects.filter(pk=self.slot["duration"]).update(is_active=False)
        rows = self.request_as(None, "services/", method="get")
        self.assertFalse(any(d["id"] == self.slot["duration"] for s in rows for d in s["durations"]))
        ServiceDuration.objects.filter(pk=self.slot["duration"]).update(is_active=True)
        self.request_as(self.customer,"bookings/",dict(self.slot,booking_date=str(timezone.localdate()),
                                                       start_time="00:00"),expected=400)
        pk = self.book()
        self.request_as(self.customer,f"bookings/{pk}/reschedule/",
                        dict(new_date=self.slot["booking_date"],new_start_time="23:59"),"put",400)
