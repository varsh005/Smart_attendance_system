import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils import timezone

from students.models import Student
from attendance.models import AttendanceRecord


def login_view(request):
    if request.user.is_authenticated:
        return redirect('core:dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('core:dashboard')
        messages.error(request, 'Invalid staff ID or password.')

    return render(request, 'core/login.html')


@login_required
def logout_view(request):
    logout(request)
    return redirect('core:login')


@login_required
def dashboard(request):
    today = timezone.localdate()

    total_students = Student.objects.count()
    trained_students = Student.objects.filter(is_trained=True).count()
    present_today = AttendanceRecord.objects.filter(date=today, status='present').count()
    absent_today = max(total_students - present_today, 0)
    attendance_pct = round((present_today / total_students) * 100, 1) if total_students else 0

    # Last 7 days trend
    trend_labels, trend_values = [], []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        count = AttendanceRecord.objects.filter(date=day, status='present').count()
        trend_labels.append(day.strftime('%a'))
        trend_values.append(count)

    # Department-wise today
    dept_qs = (AttendanceRecord.objects
               .filter(date=today, status='present')
               .values('student__department')
               .distinct())
    dept_counts = {}
    for row in AttendanceRecord.objects.filter(date=today, status='present').select_related('student'):
        dept_counts[row.student.department] = dept_counts.get(row.student.department, 0) + 1

    recent_records = (AttendanceRecord.objects
                       .select_related('student')
                       .order_by('-date', '-time_marked')[:8])

    context = {
        'total_students': total_students,
        'trained_students': trained_students,
        'present_today': present_today,
        'absent_today': absent_today,
        'attendance_pct': attendance_pct,
        'trend_labels': json.dumps(trend_labels),
        'trend_values': json.dumps(trend_values),
        'dept_labels': json.dumps(list(dept_counts.keys())),
        'dept_values': json.dumps(list(dept_counts.values())),
        'recent_records': recent_records,
        'today': today,
    }
    return render(request, 'core/dashboard.html', context)
