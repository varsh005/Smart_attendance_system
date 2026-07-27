# Deployment Guide

This app can be deployed like any Django project — but because it stores
uploaded face images and a trained recognition model **on disk** (not in the
database), there's one thing to get right that a normal Django app doesn't
need to worry about: **persistent storage**. Read the note below before
picking a host.

---

## ⚠️ Important: persistent storage

This project writes to disk in three places:
- `db.sqlite3` — students, attendance records
- `media/faces/` — captured face samples
- `media/model/` — the trained recognizer (`trainer.yml`, `labels.json`)

Most **free-tier** hosts (Render's free web service, for example) use an
**ephemeral filesystem** — anything written after deploy is wiped whenever
the app restarts or redeploys (spin-down on inactivity, new deploys, etc.).
That means students you register and attendance you mark could disappear
after the free instance sleeps and wakes back up.

For a **portfolio demo**, this is usually fine to accept and mention in your
README/interview ("deployed on a free tier with ephemeral storage — a
production deployment would add a persistent disk or move media to S3 and
the database to Postgres"). If you want data to actually persist:

- **Render** — add a [persistent disk](https://render.com/docs/disks) to
  your web service (paid, from $1/mo for 1GB) mounted at `/opt/render/project/src/media`,
  and switch the database to Render's free Postgres instance instead of SQLite.
- **PythonAnywhere** — the free tier's filesystem *is* persistent, so
  SQLite + local media work fine there with no extra config. Simpler for a
  pure portfolio demo, at the cost of a less "modern deploy" workflow.
- **Railway** — similar caveats to Render; volumes are a paid add-on.

The steps below cover **Render** (most common free choice) and
**PythonAnywhere** (simplest for keeping data).

---

## Option A: Deploy to Render

### 1. Push the project to GitHub
```bash
git init
git add .
git commit -m "Smart Attendance System"
```
Create a new repo on GitHub and push to it.

### 2. Create the web service
1. Go to [render.com](https://render.com) → **New → Web Service**.
2. Connect your GitHub repo.
3. Set:
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn smart_attendance.wsgi --log-file -`
   - **Runtime:** Python 3
4. Add these **Environment Variables** (Render dashboard → Environment):

   | Key | Value |
   |---|---|
   | `DJANGO_SECRET_KEY` | *(generate — see `.env.example`)* |
   | `DJANGO_DEBUG` | `False` |
   | `DJANGO_ALLOWED_HOSTS` | `<your-app>.onrender.com` |
   | `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://<your-app>.onrender.com` |
   | `DJANGO_BEHIND_HTTPS_PROXY` | `True` |
   | `PYTHON_VERSION` | `3.11.9` |

5. Click **Create Web Service**. Render runs `build.sh` (installs
   dependencies, collects static files, runs migrations) and starts the app.

### 3. Create your staff login on the deployed instance
Render gives you a **Shell** tab on the service page. Open it and run:
```bash
python manage.py createsuperuser
```

### 4. Visit your app
`https://<your-app>.onrender.com` — camera access works automatically since
Render serves everything over HTTPS.

> Free-tier services spin down after inactivity and take ~30–60s to wake up
> on the next visit — expect that delay on a cold start.

---

## Option B: Deploy to PythonAnywhere (keeps data between visits)

1. Sign up at [pythonanywhere.com](https://www.pythonanywhere.com) (free tier is enough).
2. **Files** tab → upload the project as a zip, or use a **Bash console**:
   ```bash
   git clone <your-repo-url>
   cd Smart_Attendance_System
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py createsuperuser
   ```
3. **Web** tab → **Add a new web app** → **Manual configuration** → Python 3.11.
4. Set the **Virtualenv** path to `/home/<you>/Smart_Attendance_System/venv`.
5. Edit the generated **WSGI configuration file** to point at
   `smart_attendance.wsgi.application` (adjust the path/import to match
   where you uploaded the project).
6. Under **Static files**, map:
   - URL `/static/` → Directory `/home/<you>/Smart_Attendance_System/staticfiles`
   - URL `/media/` → Directory `/home/<you>/Smart_Attendance_System/media`
7. Run `python manage.py collectstatic` in the console.
8. Click **Reload** on the Web tab, then visit `https://<you>.pythonanywhere.com`.

PythonAnywhere's disk is persistent by default, so `db.sqlite3` and
`media/faces/` survive restarts with no extra setup.

---

## After deploying, either way

- Log in with the superuser you created.
- **Students → Add Student**, register their face, **Train Model Now**.
- **Mark Attendance → Start Scanning** — camera prompts should appear since
  the site is served over HTTPS (required by browsers for camera access on
  any host other than `localhost`).

## Common deployment errors

| Symptom | Fix |
|---|---|
| `ImportError: libGL.so.1` on build | Make sure `requirements.txt` uses `opencv-contrib-python-headless`, not the plain `opencv-contrib-python` (already set in this project). |
| Camera won't start on the live site | Confirm the URL is `https://`, not `http://` — browsers block camera access over plain HTTP except on `localhost`. |
| `CSRF verification failed` on live site | Set `DJANGO_CSRF_TRUSTED_ORIGINS` to your exact `https://` domain. |
| 400 Bad Request on every page | `DJANGO_ALLOWED_HOSTS` doesn't match your live domain — update it. |
| Static files (CSS) missing / unstyled site | Re-run `collectstatic`; confirm `whitenoise` is installed and in `MIDDLEWARE`. |
