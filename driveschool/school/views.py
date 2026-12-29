"""v1 JSON API and minimal server-rendered pages."""
import json

from django.http import JsonResponse
from django.shortcuts import render

from common.auth import error, require_role
from common.clock import iso, now as clock_now, parse_dt
from .models import Booking, Coach, Slot, Student


def _body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


def _slot_json(slot, when):
    full = Booking.objects.filter(slot=slot, status="confirmed").exists()
    return {
        "id": slot.id,
        "coach_id": slot.coach_id,
        "coach_name": slot.coach.name,
        "starts_at": iso(slot.starts_at),
        "ends_at": iso(slot.ends_at),
        "is_full": full,
        "status": "full" if full else "available",
    }


def _booking_json(booking, when):
    return {
        "id": booking.id,
        "student_id": booking.student_id,
        "student_name": booking.student.name,
        "slot_id": booking.slot_id,
        "status": booking.status,
        "created_at": iso(booking.created_at),
        "cancelled_at": iso(booking.cancelled_at),
        "slot": _slot_json(booking.slot, when),
    }


def api_health(request):
    return JsonResponse({"ok": True, "version": "v1"})


def api_slots(request):
    when = clock_now()
    if request.method == "GET":
        slots = Slot.objects.select_related("coach").all()
        return JsonResponse({"slots": [_slot_json(slot, when) for slot in slots]})
    if request.method == "POST":
        actor_id, denied = require_role(request, "coach")
        if denied:
            return denied
        data = _body(request)
        if data is None:
            return error("invalid_json", "请求体不是合法 JSON。", 400)
        coach_id = data.get("coach_id") or actor_id
        coach = Coach.objects.filter(pk=coach_id).first()
        if not coach:
            return error("coach_not_found", "教练不存在。", 404)
        try:
            starts_at = parse_dt(data.get("starts_at"))
            ends_at = parse_dt(data.get("ends_at"))
        except (TypeError, ValueError):
            return error("invalid_datetime", "starts_at 与 ends_at 必须是 ISO 时间。", 400)
        if ends_at <= starts_at:
            return error("invalid_time_range", "结束时间必须晚于开始时间。", 400)
        slot = Slot.objects.create(coach=coach, starts_at=starts_at, ends_at=ends_at, created_at=when)
        return JsonResponse({"slot": _slot_json(slot, when)}, status=201)
    return error("method_not_allowed", "不支持的方法。", 405)


def api_slot_detail(request, slot_id):
    if request.method != "GET":
        return error("method_not_allowed", "不支持的方法。", 405)
    slot = Slot.objects.select_related("coach").filter(pk=slot_id).first()
    if not slot:
        return error("slot_not_found", "时段不存在。", 404)
    return JsonResponse({"slot": _slot_json(slot, clock_now())})


def api_bookings(request):
    if request.method != "POST":
        return error("method_not_allowed", "不支持的方法。", 405)
    actor_id, denied = require_role(request, "student")
    if denied:
        return denied
    student = Student.objects.filter(pk=actor_id).first()
    if not student:
        return error("student_not_found", "学员不存在。", 404)
    data = _body(request)
    if data is None:
        return error("invalid_json", "请求体不是合法 JSON。", 400)
    slot = Slot.objects.select_related("coach").filter(pk=data.get("slot_id")).first()
    if not slot:
        return error("slot_not_found", "时段不存在。", 404)
    when = clock_now()
    if student.lesson_balance < 1:
        return error("insufficient_lessons", "课时余额不足。", 409)
    if slot.is_full:
        return error("slot_full", "该时段已满。", 409)
    booking = Booking.objects.create(
        student=student,
        slot=slot,
        status="confirmed",
        created_at=when,
    )
    return JsonResponse({"booking": _booking_json(booking, when)}, status=201)


def api_booking_cancel(request, booking_id):
    if request.method != "POST":
        return error("method_not_allowed", "不支持的方法。", 405)
    actor_id, denied = require_role(request, "student")
    if denied:
        return denied
    booking = Booking.objects.select_related("student", "slot", "slot__coach").filter(pk=booking_id).first()
    if not booking:
        return error("booking_not_found", "预约不存在。", 404)
    if booking.student_id != actor_id:
        return error("forbidden", "只能取消自己的预约。", 403)
    if booking.status != "confirmed":
        return error("not_cancellable", "该预约不可取消。", 409)
    when = clock_now()
    booking.status = "cancelled"
    booking.cancelled_at = when
    booking.save(update_fields=["status", "cancelled_at"])
    return JsonResponse({"booking": _booking_json(booking, when), "refunded": False})


def api_my_bookings(request):
    if request.method != "GET":
        return error("method_not_allowed", "不支持的方法。", 405)
    actor_id, denied = require_role(request, "student")
    if denied:
        return denied
    when = clock_now()
    bookings = Booking.objects.select_related("student", "slot", "slot__coach").filter(student_id=actor_id)
    return JsonResponse({"bookings": [_booking_json(b, when) for b in bookings]})


def api_student_bookings(request, student_id):
    if request.method != "GET":
        return error("method_not_allowed", "不支持的方法。", 405)
    when = clock_now()
    bookings = Booking.objects.select_related("student", "slot", "slot__coach").filter(student_id=student_id)
    return JsonResponse({"student_id": student_id, "bookings": [_booking_json(b, when) for b in bookings]})


def api_coach_roster(request, slot_id):
    if request.method != "GET":
        return error("method_not_allowed", "不支持的方法。", 405)
    slot = Slot.objects.select_related("coach").filter(pk=slot_id).first()
    if not slot:
        return error("slot_not_found", "时段不存在。", 404)
    when = clock_now()
    bookings = Booking.objects.select_related("student", "slot", "slot__coach").filter(slot=slot)
    return JsonResponse({"slot": _slot_json(slot, when), "roster": [_booking_json(b, when) for b in bookings]})


def home(request):
    when = clock_now()
    slots = Slot.objects.select_related("coach").all()
    return render(request, "school/slots.html", {"slots": [_slot_json(s, when) for s in slots]})


def my_bookings_page(request):
    return render(request, "school/my_bookings.html")


def roster_page(request, slot_id):
    slot = Slot.objects.select_related("coach").filter(pk=slot_id).first()
    return render(request, "school/roster.html", {"slot": slot})
