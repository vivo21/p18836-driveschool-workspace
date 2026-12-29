"""v1 smoke tests: the old flows that must keep working."""
import json
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from .models import Booking, Coach, Slot, Student


class V1SmokeTests(TestCase):
    def setUp(self):
        self.student = Student.objects.create(name="测试学员", email="smoke@example.test", lesson_balance=5)
        self.coach = Coach.objects.create(name="测试教练", car_plate="SMOKE001")
        self.slot = Slot.objects.create(
            coach=self.coach,
            starts_at=timezone.now() + timedelta(days=3),
            ends_at=timezone.now() + timedelta(days=3, hours=1),
        )

    def post_json(self, url, payload, role=None, actor_id=None):
        headers = {}
        if role:
            headers["HTTP_X_ACTOR_ROLE"] = role
            headers["HTTP_X_ACTOR_ID"] = str(actor_id)
        return self.client.post(url, data=json.dumps(payload), content_type="application/json", **headers)

    def test_coach_publishes_slot(self):
        starts_at = timezone.now() + timedelta(days=4)
        response = self.post_json(
            "/api/slots/",
            {"coach_id": self.coach.id, "starts_at": starts_at.isoformat(), "ends_at": (starts_at + timedelta(hours=1)).isoformat()},
            role="coach",
            actor_id=self.coach.id,
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Slot.objects.filter(coach=self.coach, starts_at=starts_at).exists())

    def test_student_books_available_slot(self):
        response = self.post_json("/api/bookings/", {"slot_id": self.slot.id}, role="student", actor_id=self.student.id)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Booking.objects.filter(student=self.student, slot=self.slot, status="confirmed").exists())

    def test_student_lists_own_bookings(self):
        Booking.objects.create(student=self.student, slot=self.slot, status="confirmed")
        response = self.client.get("/api/me/bookings/", HTTP_X_ACTOR_ROLE="student", HTTP_X_ACTOR_ID=str(self.student.id))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["bookings"]), 1)

    def test_coach_sees_slot_roster(self):
        Booking.objects.create(student=self.student, slot=self.slot, status="confirmed")
        response = self.client.get(
            f"/api/coach/slots/{self.slot.id}/roster/",
            HTTP_X_ACTOR_ROLE="coach",
            HTTP_X_ACTOR_ID=str(self.coach.id),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["roster"]), 1)
