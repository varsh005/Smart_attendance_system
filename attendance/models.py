from django.db import models
from django.utils import timezone

from students.models import Student


class AttendanceRecord(models.Model):
    STATUS_CHOICES = [
        ('present', 'Present'),
        ('absent', 'Absent'),
    ]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(default=timezone.localdate)
    time_marked = models.TimeField(auto_now_add=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='present')
    confidence = models.FloatField(null=True, blank=True, help_text='LBPH distance score at time of match (lower = more confident).')
    marked_by_face_scan = models.BooleanField(default=True)

    class Meta:
        ordering = ['-date', '-time_marked']
        unique_together = ('student', 'date')

    def __str__(self):
        return f'{self.student.roll_no} — {self.date} — {self.status}'
