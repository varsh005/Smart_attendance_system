# 🎓 Smart Attendance System

A face-recognition based attendance system for colleges and schools, built with
Django and OpenCV. Staff register students by capturing a short set of face
samples from a webcam; the system trains a recognition model and then marks
attendance automatically as students look into the camera — no cards, no
manual roll call.

Built as a portfolio-ready full-stack project: Django backend, server-rendered
UI (no separate frontend build step), a real computer-vision pipeline, and a
data dashboard.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-5.2-green)
![OpenCV](https://img.shields.io/badge/OpenCV-LBPH-red)
![SQLite](https://img.shields.io/badge/Database-SQLite-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ✨ Features

- **Face-recognition attendance** — OpenCV Haar Cascade for face detection +
  LBPH (Local Binary Patterns Histograms) for recognition. Runs on CPU, no
  GPU or paid API required.
- **Guided face registration** — capture 20 samples per student through the
  browser webcam with live progress feedback.
- **One-click model training** — retrains the recognizer over every
  registered student whenever new faces are added.
- **Live attendance scanning** — a continuously scanning camera view marks
  students present in real time, with duplicate-scan protection (one
  present record per student per day).
- **Analytics dashboard** — today's attendance rate, a 7-day trend chart,
  and a department-wise breakdown (Chart.js).
- **Filterable attendance register** — filter by date range, department, or
  roll number; export results to CSV.
- **Student management** — add, edit, and remove students, each with a
  profile photo and department/year/section metadata.
- **Django admin** — full administrative access to every model out of the box.

---

## 🌐 Live Demo link:
https://smart-attendance-system-fkuf.onrender.com

**Demo Credentials**
- **Staff ID:** 'admin'
- **Password:** `Admin@12345`

---

## 📸 Screenshots

### Dashboard page
![Dashboard](screenshots/dashboard.png)

### Students page
![students](screenshots/students.png)

### Mark Attendance page
![Mark-attendance](screenshots/mark-attendance.png)

### Attendance Records page 
![Attendance-records](screenshots/attendance-records.png)

---

## 🛠️ Tech Stack

| Layer            | Technology                                   |
|-------------------|-----------------------------------------------|
| Backend           | Django 5                                      |
| Face detection    | OpenCV Haar Cascade Classifier                |
| Face recognition  | OpenCV LBPH Face Recognizer                   |
| Frontend          | Django templates, vanilla JS, Chart.js        |
| Camera capture    | Browser `getUserMedia` + `<canvas>`           |
| Database          | SQLite (default; swap via `DATABASES`)        |

No React build step, no npm — everything runs from `manage.py runserver`.

---

## 🔍 How the recognition pipeline works

1. **Register** — the browser captures webcam frames and posts each one to
   the server. The server detects the largest face with a Haar Cascade,
   crops and normalizes it to 200×200 grayscale, and saves it under
   `media/faces/<roll_no>/`.
2. **Train** — `faceengine/recognizer.py` reads every student's saved
   samples, fits an `cv2.face.LBPHFaceRecognizer`, and writes
   `media/model/trainer.yml` plus a `labels.json` mapping label IDs to
   roll numbers.
3. **Recognize** — during live scanning, each captured frame is run through
   the same detector, then each detected face is passed to
   `recognizer.predict()`. Matches with a distance below
   `FACE_MATCH_THRESHOLD` (see `settings.py`) are accepted; anything else
   is treated as unknown. On a match, an `AttendanceRecord` is created for
   that student for today (or left alone if one already exists).

This design was chosen deliberately over `dlib`-based face-recognition
libraries: LBPH ships inside `opencv-contrib-python`, installs with a
single `pip install`, and needs no compiled dependencies — important for a
project meant to run on a typical Windows/laptop dev setup.

---

## 📁 Project Structure

```
Smart_Attendance_System/
├── manage.py
├── requirements.txt
├── smart_attendance/        # Project settings, URLs, WSGI/ASGI
├── core/                    # Auth (login/logout) + analytics dashboard
├── students/                # Student CRUD + face registration & training APIs
├── attendance/               # Live recognition API + attendance records/reports
├── faceengine/
│   └── recognizer.py        # OpenCV detection / training / recognition engine
├── templates/                # Django templates (base + per-app)
├── static/
│   ├── css/style.css        # Design system
│   └── js/camera.js         # Shared webcam capture helpers
└── media/                    # Uploaded photos, face samples, trained model
```

---

## ⚙️Setup

```bash
# 1. Clone and enter the project
cd Smart_Attendance_System

# 2. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations
python manage.py makemigrations
python manage.py migrate

# 5. Create a staff account
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` and sign in with the superuser account you
created. A webcam (and browser permission to use it) is required for face
registration and attendance scanning — Chrome or Edge over `http://localhost`
work without HTTPS; scanning over a network IP requires HTTPS due to browser
camera-permission rules.

---

### ▶️ Typical first run

1. **Students → Add Student** — enter roll number, name, department, etc.
2. You're redirected to **Register Face** — click *Start Auto-Capture* and
   turn your head slightly through the sequence until all 20 slots fill.
3. Click **Train Model Now**.
4. Go to **Mark Attendance → Start Scanning** — the system recognizes the
   registered student and marks them present, with a live confirmation stamp.
5. Check **Dashboard** or **Attendance Records** to see the result.

---

## 🧩 Configuration

Key tunables live in `smart_attendance/settings.py`:

| Setting                  | Purpose                                                   |
|----------------------------|-------------------------------------------------------------|
| `FACE_SAMPLES_REQUIRED`   | Samples captured per student during registration (default 20) |
| `FACE_MATCH_THRESHOLD`    | Max LBPH distance to accept a match (lower = stricter)     |

---

## 💡 Notes & Extension Ideas

- Currently one attendance session per student per day. Extending to
  period-wise/subject-wise attendance only requires adding a `session`
  field to `AttendanceRecord` and adjusting the `unique_together` constraint.
- For production use, move `SECRET_KEY` and `DEBUG` to environment
  variables (already wired via `os.environ` in `settings.py`), switch to
  PostgreSQL, and serve `media/` from behind authentication if student
  photos are sensitive.
- The LBPH model is a lightweight, classical approach best suited to
  small-to-medium class sizes and controlled lighting. For larger deployments,
  consider swapping `faceengine/recognizer.py` for a deep embedding-based
  approach (e.g. FaceNet/ArcFace) behind the same interface.

---

## 🚀 Deployment

Want to put this online for a resume link? See **[DEPLOYMENT.md](DEPLOYMENT.md)**
for step-by-step instructions (Render and PythonAnywhere), including an
important note on persistent storage for face data — this app writes to
disk, not just the database, so it needs slightly different handling than a
typical Django deploy.

---

## 🧠 Skills Demonstrated

- Python
- Django
- OpenCV
- Computer Vision
- Face Recognition
- SQLite
- HTML
- CSS
- JavaScript
- Chart.js
- Authentication
- CRUD Operations
- Data Visualization

---

## 🔐 Security

- Password-protected login
- CSRF protection
- Django Authentication
- Duplicate attendance prevention

---

## 🔮 Future Improvements

- Deep learning face recognition (FaceNet/ArcFace)
- Multiple camera support
- Cloud database integration
- Email attendance reports
- SMS notifications
- Subject-wise attendance
- QR code fallback
- Docker deployment

---

## 📌 Highlights

- Automated attendance using face recognition
- Captures 20 face samples for each student
- Real-time recognition with OpenCV LBPH
- Duplicate attendance prevention
- Interactive analytics dashboard
- CSV export for attendance reports

---

## 📃 License

This project is built for educational/portfolio purposes


