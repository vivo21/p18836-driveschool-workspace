"""URL routes for the driveschool v1 workspace."""
from django.contrib import admin
from django.urls import path

from school import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("me/", views.my_bookings_page, name="my-bookings-page"),
    path("coach/slots/<int:slot_id>/", views.roster_page, name="roster-page"),
    path("api/health/", views.api_health, name="api-health"),
    path("api/slots/", views.api_slots, name="api-slots"),
    path("api/slots/<int:slot_id>/", views.api_slot_detail, name="api-slot-detail"),
    path("api/bookings/", views.api_bookings, name="api-bookings"),
    path("api/bookings/<int:booking_id>/cancel/", views.api_booking_cancel, name="api-booking-cancel"),
    path("api/me/bookings/", views.api_my_bookings, name="api-my-bookings"),
    path("api/students/<int:student_id>/bookings/", views.api_student_bookings, name="api-student-bookings"),
    path("api/coach/slots/<int:slot_id>/roster/", views.api_coach_roster, name="api-coach-roster"),
]
