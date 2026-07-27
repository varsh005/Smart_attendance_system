import csv
import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from faceengine import recognizer
from students.models import Student
from .models import AttendanceRecord


@login_required
@ensure_csrf_cookie
def mark_attendance(request):
    already_today = AttendanceRecord.objects.filter(date=timezone.localdate()).select_related('student')
    return render(request, 'attendance/mark.html', {
        'model_ready': recognizer.model_exists(),
        'already_marked': already_today,
    })


@login_required
@require_POST
def api_recognize(request):
    """Receives one frame from the live camera feed, recognizes any
    faces in it, and marks attendance for confident matches (once per
    student per day)."""
    if not recognizer.model_exists():
        return JsonResponse({'ok': False, 'error': 'The face recognition model has not been trained yet. Register and train students first.'}, status=400)

    try:
        payload = json.loads(request.body)
        frame = recognizer.decode_base64_image(payload['image'])
    except Exception as exc:  # noqa: BLE001
        return JsonResponse({'ok': False, 'error': f'Bad frame: {exc}'}, status=400)

    matches = recognizer.recognize(frame)
    today = timezone.localdate()
    results = []

    for match in matches:
        if not match['matched']:
            results.append({'status': 'unknown', 'box': match['box']})
            continue

        try:
            student = Student.objects.get(roll_no=match['roll_no'])
        except Student.DoesNotExist:
            results.append({'status': 'unknown', 'box': match['box']})
            continue

        record, created = AttendanceRecord.objects.get_or_create(
            student=student,
            date=today,
            defaults={'status': 'present', 'confidence': match['confidence']},
        )

        results.append({
            'status': 'newly_marked' if created else 'already_marked',
            'roll_no': student.roll_no,
            'name': student.name,
            'department': student.department,
            'confidence': match['confidence'],
            'box': match['box'],
            'time': record.time_marked.strftime('%I:%M %p'),
        })

    return JsonResponse({'ok': True, 'results': results})


@login_required
def records(request):
    qs = AttendanceRecord.objects.select_related('student').all()

    date_from = request.GET.get('from')
    date_to = request.GET.get('to')
    department = request.GET.get('department', '').strip()
    roll_no = request.GET.get('roll_no', '').strip()

    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if department:
        qs = qs.filter(student__department__icontains=department)
    if roll_no:
        qs = qs.filter(student__roll_no__icontains=roll_no)

    departments = Student.objects.values_list('department', flat=True).distinct()

    return render(request, 'attendance/records.html', {
        'records': qs[:500],
        'departments': departments,
        'filters': {
            'from': date_from or '', 'to': date_to or '',
            'department': department, 'roll_no': roll_no,
        },
        'total': qs.count(),
    })


@login_required
def export_csv(request):
    qs = AttendanceRecord.objects.select_related('student').all()

    date_from = request.GET.get('from')
    date_to = request.GET.get('to')
    department = request.GET.get('department', '').strip()
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if department:
        qs = qs.filter(student__department__icontains=department)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance_records.csv"'
    writer = csv.writer(response)
    writer.writerow(['Roll No', 'Name', 'Department', 'Date', 'Time', 'Status', 'Confidence'])
    for r in qs:
        writer.writerow([r.student.roll_no, r.student.name, r.student.department,
                          r.date, r.time_marked, r.status, r.confidence])
    return response
