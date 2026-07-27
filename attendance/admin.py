from django.contrib import admin
from .models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ('student', 'date', 'time_marked', 'status', 'confidence', 'marked_by_face_scan')
    list_filter = ('status', 'date', 'student__department')
    search_fields = ('student__roll_no', 'student__name')
    date_hierarchy = 'date'
