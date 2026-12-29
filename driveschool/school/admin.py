from django.contrib import admin

from .models import Booking, Coach, Slot, Student

admin.site.register(Student)
admin.site.register(Coach)
admin.site.register(Slot)
admin.site.register(Booking)
