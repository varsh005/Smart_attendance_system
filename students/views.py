import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from faceengine import recognizer
from .forms import StudentForm
from .models import Student


@login_required
def student_list(request):
    query = request.GET.get('q', '').strip()
    students = Student.objects.all()
    if query:
        students = students.filter(name__icontains=query) | students.filter(roll_no__icontains=query)
    context = {
        'students': students.order_by('roll_no'),
        'query': query,
        'total_count': Student.objects.count(),
        'trained_count': Student.objects.filter(is_trained=True).count(),
    }
    return render(request, 'students/list.html', context)


@login_required
def student_add(request):
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES)
        if form.is_valid():
            student = form.save()
            messages.success(request, f'{student.name} was added. Next, register their face.')
            return redirect('students:register_face', pk=student.pk)
    else:
        form = StudentForm()
    return render(request, 'students/add.html', {'form': form})


@login_required
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, 'Student record updated.')
            return redirect('students:detail', pk=student.pk)
    else:
        form = StudentForm(instance=student)
    return render(request, 'students/add.html', {'form': form, 'student': student, 'editing': True})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    records = student.attendance_records.order_by('-date')[:30]
    return render(request, 'students/detail.html', {'student': student, 'records': records})


@login_required
@require_POST
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    name = student.name
    recognizer.clear_samples(student.roll_no)
    student.delete()
    messages.success(request, f'{name} was removed from the register.')
    return redirect('students:list')


@login_required
@ensure_csrf_cookie
def register_face(request, pk):
    student = get_object_or_404(Student, pk=pk)
    return render(request, 'students/register_face.html', {
        'student': student,
        'samples_required': settings.FACE_SAMPLES_REQUIRED,
    })


@login_required
@require_POST
def api_capture_sample(request, pk):
    """Receives one base64 JPEG frame from the browser, detects the
    largest face in it, stores a normalized crop as a training sample."""
    student = get_object_or_404(Student, pk=pk)
    try:
        payload = json.loads(request.body)
        image_data = payload['image']
        frame = recognizer.decode_base64_image(image_data)
        faces = recognizer.detect_faces(frame)

        if not faces:
            return JsonResponse({'ok': False, 'error': 'No face detected. Face the camera directly and ensure good lighting.'})
        if len(faces) > 1:
            return JsonResponse({'ok': False, 'error': 'More than one face detected. Only one person should be in frame.'})

        _x, _y, _w, _h, crop = faces[0]
        count = recognizer.save_face_sample(student.roll_no, crop)

        student.face_samples_count = count
        student.is_trained = False
        student.save(update_fields=['face_samples_count', 'is_trained'])

        return JsonResponse({
            'ok': True,
            'count': count,
            'required': settings.FACE_SAMPLES_REQUIRED,
            'complete': count >= settings.FACE_SAMPLES_REQUIRED,
        })
    except Exception as exc:  # noqa: BLE001 — surfaced to the capture UI
        return JsonResponse({'ok': False, 'error': str(exc)}, status=400)


@login_required
@require_POST
def api_train_model(request):
    """Retrains the LBPH model over every student's stored samples."""
    try:
        num_students, num_samples = recognizer.train_model()
        Student.objects.filter(face_samples_count__gt=0).update(is_trained=True)
        return JsonResponse({
            'ok': True,
            'students_trained': num_students,
            'samples_used': num_samples,
        })
    except ValueError as exc:
        return JsonResponse({'ok': False, 'error': str(exc)}, status=400)
    except Exception as exc:  # noqa: BLE001
        return JsonResponse({'ok': False, 'error': f'Training failed: {exc}'}, status=500)
