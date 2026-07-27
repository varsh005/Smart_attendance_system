from django.db import models


class Student(models.Model):
    YEAR_CHOICES = [
        ('1', '1st Year'),
        ('2', '2nd Year'),
        ('3', '3rd Year'),
        ('4', '4th Year'),
    ]

    roll_no = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    department = models.CharField(max_length=100)
    year = models.CharField(max_length=1, choices=YEAR_CHOICES, default='1')
    section = models.CharField(max_length=10, blank=True)
    email = models.EmailField(blank=True)
    photo = models.ImageField(upload_to='students/photos/', blank=True, null=True)

    face_samples_count = models.PositiveIntegerField(default=0)
    is_trained = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['roll_no']

    def __str__(self):
        return f'{self.roll_no} — {self.name}'

    @property
    def registration_complete(self):
        from django.conf import settings
        return self.face_samples_count >= settings.FACE_SAMPLES_REQUIRED
