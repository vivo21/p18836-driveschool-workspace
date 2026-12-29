"""v1 data model for the driving school.

v1 already knows students, coaches, slots and confirmed/cancelled bookings.
Lesson balances are maintained by hand (no ledger yet), there is no weekly
limit, no no-show state, no freeze and no waitlist.
"""
from django.db import models
from django.utils import timezone


class Student(models.Model):
    name = models.CharField(max_length=80)
    email = models.EmailField(max_length=120, unique=True)
    lesson_balance = models.IntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Coach(models.Model):
    name = models.CharField(max_length=80)
    car_plate = models.CharField(max_length=20, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Slot(models.Model):
    coach = models.ForeignKey(Coach, on_delete=models.CASCADE, related_name="slots")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["starts_at", "id"]

    @property
    def is_full(self):
        return self.bookings.filter(status="confirmed").count() >= 1

    def __str__(self):
        return f"{self.coach.name} {self.starts_at:%Y-%m-%d %H:%M}"


class Booking(models.Model):
    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_CONFIRMED, "已确认"),
        (STATUS_CANCELLED, "已取消"),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="bookings")
    slot = models.ForeignKey(Slot, on_delete=models.CASCADE, related_name="bookings")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_CONFIRMED)
    created_at = models.DateTimeField(default=timezone.now)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "id"]

    def __str__(self):
        return f"{self.student.name} -> {self.slot_id} ({self.status})"
