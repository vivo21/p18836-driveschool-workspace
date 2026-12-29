"""Deterministic synthetic seed for the driving school.

SEED=20261227, 300 students, 40 coaches, 800 slots, 600 bookings and (on the
reference branches, which have a LessonLedger model) 400 lesson-ledger entries.
"""
import random
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from common.clock import parse_dt
from school.models import Booking, Coach, Slot, Student

SEED = 20261227
STUDENT_COUNT = 300
COACH_COUNT = 40
SLOT_COUNT = 800
BOOKING_COUNT = 600
LEDGER_COUNT = 400
DEFAULT_ANCHOR = "2026-12-28T09:00:00+08:00"


def ledger_model():
    try:
        return apps.get_model("school", "LessonLedger", require_ready=False)
    except LookupError:
        return None


class Command(BaseCommand):
    help = "Seed deterministic synthetic driving-school data."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Flush existing data and restart identities.")
        parser.add_argument("--anchor", default=DEFAULT_ANCHOR, help="ISO anchor for deterministic timestamps.")

    def handle(self, *args, **options):
        if options["reset"]:
            call_command("flush", interactive=False, verbosity=0)

        anchor = parse_dt(options["anchor"])
        local_anchor = anchor.astimezone(ZoneInfo(settings.TIME_ZONE))
        anchor_day = local_anchor.replace(hour=0, minute=0, second=0, microsecond=0)
        rng = random.Random(SEED)
        Ledger = ledger_model()

        students = [
            Student(
                name=f"学员{i:03d}",
                email=f"student{i:03d}@example.test",
                lesson_balance=2 + (i % 5),
                created_at=anchor_day + timedelta(minutes=i),
            )
            for i in range(STUDENT_COUNT)
        ]
        Student.objects.bulk_create(students)
        students = list(Student.objects.order_by("id"))

        coaches = [
            Coach(
                name=f"教练{i:02d}",
                car_plate=f"SYN{i:04d}",
                created_at=anchor_day + timedelta(minutes=i),
            )
            for i in range(COACH_COUNT)
        ]
        Coach.objects.bulk_create(coaches)
        coaches = list(Coach.objects.order_by("id"))

        # 4 weeks x 5 weekdays x 40 coaches = 800 slots.
        slots = []
        for week in range(4):
            for day in range(5):
                for coach_index, coach in enumerate(coaches):
                    starts_at = anchor_day + timedelta(
                        days=week * 7 + day,
                        hours=9 + (coach_index % 8),
                    )
                    slots.append(
                        Slot(
                            coach=coach,
                            starts_at=starts_at,
                            ends_at=starts_at + timedelta(hours=1),
                            created_at=anchor_day + timedelta(days=week * 7 + day),
                        )
                    )
        Slot.objects.bulk_create(slots)
        slots = list(Slot.objects.order_by("starts_at", "id"))
        slots_by_week = [slots[w * 200:(w + 1) * 200] for w in range(4)]

        # 150 bookings per week, each student at most once per week (well below
        # the round-1 cap of 3), 600 bookings over distinct slots.
        bookings = []
        for week in range(4):
            week_slots = list(slots_by_week[week])
            rng.shuffle(week_slots)
            chosen_slots = week_slots[:150]
            week_students = students[week * 150:(week + 1) * 150] if week < 2 else students[(week - 2) * 150:(week - 1) * 150]
            for j, (slot, student) in enumerate(zip(chosen_slots, week_students)):
                created_at = anchor_day + timedelta(days=week * 7, hours=j % 24, minutes=j % 60)
                cancelled = (week * 150 + j) % 6 == 0
                bookings.append(
                    Booking(
                        student=student,
                        slot=slot,
                        status="cancelled" if cancelled else "confirmed",
                        created_at=created_at,
                        cancelled_at=created_at + timedelta(days=1) if cancelled else None,
                    )
                )
        Booking.objects.bulk_create(bookings)

        ledger_entries = 0
        if Ledger is not None:
            ledger_rows = []
            for index, student in enumerate(students):
                balance = 2 + (index % 5)
                purchased_at = anchor_day - timedelta(days=30) + timedelta(minutes=index)
                if index < 100:
                    ledger_rows.append(
                        Ledger(
                            student=student,
                            delta=1,
                            reason="package_purchase",
                            memo="合成课时包购买（拆分）",
                            created_at=purchased_at,
                        )
                    )
                    ledger_rows.append(
                        Ledger(
                            student=student,
                            delta=balance - 1,
                            reason="package_purchase",
                            memo="合成课时包购买",
                            created_at=purchased_at + timedelta(seconds=1),
                        )
                    )
                else:
                    ledger_rows.append(
                        Ledger(
                            student=student,
                            delta=balance,
                            reason="package_purchase",
                            memo="合成课时包购买",
                            created_at=purchased_at,
                        )
                    )
            Ledger.objects.bulk_create(ledger_rows)
            ledger_entries = len(ledger_rows)

        self.stdout.write(
            f"seeded students={Student.objects.count()} coaches={Coach.objects.count()} "
            f"slots={Slot.objects.count()} bookings={Booking.objects.count()} "
            f"ledger_entries={ledger_entries} seed={SEED} anchor={anchor.isoformat()}"
        )
