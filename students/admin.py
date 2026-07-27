from django.contrib import admin
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('roll_no', 'name', 'department', 'year', 'section',
                     'face_samples_count', 'is_trained', 'created_at')
    list_filter = ('department', 'year', 'is_trained')
    search_fields = ('roll_no', 'name', 'email')
