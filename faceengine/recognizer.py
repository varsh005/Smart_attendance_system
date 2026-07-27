"""
faceengine.recognizer
======================
A small, dependency-light face recognition engine built entirely on
OpenCV (Haar Cascade for detection + LBPH for recognition). No dlib,
no external face-recognition service, no GPU needed — deliberately
chosen so the project installs cleanly anywhere `opencv-contrib-python`
does.

Pipeline
--------
1. REGISTER  : capture N cropped, grayscale face samples per student
               -> media/faces/<roll_no>/sample_XX.jpg
2. TRAIN     : read every student's samples, fit an LBPH recognizer
               -> media/model/trainer.yml + media/model/labels.json
3. RECOGNIZE : detect faces in a live frame, predict against the
               trained model, return matches above a confidence bar.
"""

import base64
import json
import re
from pathlib import Path

import cv2
import numpy as np
from django.conf import settings

FACE_SIZE = (200, 200)  # normalized width/height for every stored sample


# ---------------------------------------------------------------------------
# Detection helpers
# ---------------------------------------------------------------------------

def get_face_detector():
    """Load OpenCV's bundled frontal-face Haar Cascade."""
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        raise RuntimeError('Could not load Haar Cascade classifier.')
    return detector


def decode_base64_image(data_url: str) -> np.ndarray:
    """Turn a `data:image/jpeg;base64,...` string from the browser's
    <canvas> capture into a BGR OpenCV image."""
    if ',' in data_url:
        data_url = data_url.split(',', 1)[1]
    binary = base64.b64decode(data_url)
    arr = np.frombuffer(binary, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError('Could not decode image data from browser.')
    return img


def detect_faces(bgr_image: np.ndarray):
    """Return a list of (x, y, w, h, gray_face_crop) for every face found,
    largest first."""
    gray = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    detector = get_face_detector()
    boxes = detector.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=6, minSize=(90, 90)
    )
    boxes = sorted(boxes, key=lambda b: b[2] * b[3], reverse=True)
    faces = []
    for (x, y, w, h) in boxes:
        crop = cv2.resize(gray[y:y + h, x:x + w], FACE_SIZE)
        faces.append((int(x), int(y), int(w), int(h), crop))
    return faces


# ---------------------------------------------------------------------------
# Sample storage
# ---------------------------------------------------------------------------

def _safe_roll_dir(roll_no: str) -> Path:
    safe = re.sub(r'[^A-Za-z0-9_-]', '_', roll_no)
    folder = Path(settings.FACE_SAMPLES_DIR) / safe
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def save_face_sample(roll_no: str, gray_face: np.ndarray) -> int:
    """Save one cropped face sample for a student. Returns the total
    number of samples now stored for that student."""
    folder = _safe_roll_dir(roll_no)
    existing = sorted(folder.glob('sample_*.jpg'))
    next_index = len(existing) + 1
    out_path = folder / f'sample_{next_index:03d}.jpg'
    cv2.imwrite(str(out_path), gray_face)
    return next_index


def sample_count(roll_no: str) -> int:
    folder = Path(settings.FACE_SAMPLES_DIR) / re.sub(r'[^A-Za-z0-9_-]', '_', roll_no)
    if not folder.exists():
        return 0
    return len(list(folder.glob('sample_*.jpg')))


def clear_samples(roll_no: str):
    folder = _safe_roll_dir(roll_no)
    for f in folder.glob('sample_*.jpg'):
        f.unlink()


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def train_model():
    """Train an LBPH recognizer over every student folder found under
    FACE_SAMPLES_DIR. Writes trainer.yml + labels.json.

    Returns (num_students_trained, num_samples_used).
    Raises ValueError if there isn't enough data to train on.
    """
    samples_root = Path(settings.FACE_SAMPLES_DIR)
    model_dir = Path(settings.FACE_MODEL_DIR)
    model_dir.mkdir(parents=True, exist_ok=True)

    faces, labels = [], []
    label_to_roll = {}
    next_label = 0

    for roll_dir in sorted(samples_root.iterdir()):
        if not roll_dir.is_dir():
            continue
        image_paths = sorted(roll_dir.glob('sample_*.jpg'))
        if not image_paths:
            continue
        label_to_roll[next_label] = roll_dir.name
        for img_path in image_paths:
            img = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            if img is None:
                continue
            faces.append(img)
            labels.append(next_label)
        next_label += 1

    if next_label < 1 or len(faces) < 5:
        raise ValueError(
            'Not enough registered face data to train yet. '
            'Register at least one student with several samples first.'
        )

    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(faces, np.array(labels))
    recognizer.write(str(model_dir / 'trainer.yml'))

    with open(model_dir / 'labels.json', 'w') as f:
        json.dump(label_to_roll, f)

    return next_label, len(faces)


# ---------------------------------------------------------------------------
# Recognition
# ---------------------------------------------------------------------------

def model_exists() -> bool:
    model_dir = Path(settings.FACE_MODEL_DIR)
    return (model_dir / 'trainer.yml').exists() and (model_dir / 'labels.json').exists()


def load_model():
    """Load the trained recognizer + label map. Returns (recognizer, labels_map)
    where labels_map maps int label -> roll_no string."""
    model_dir = Path(settings.FACE_MODEL_DIR)
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read(str(model_dir / 'trainer.yml'))
    with open(model_dir / 'labels.json') as f:
        raw_labels = json.load(f)
    labels_map = {int(k): v for k, v in raw_labels.items()}
    return recognizer, labels_map


def recognize(bgr_image: np.ndarray, threshold: float = None):
    """Detect + recognize every face in a frame.

    Returns a list of dicts:
        {roll_no, confidence, box: (x, y, w, h), matched: bool}
    `matched` is False (roll_no=None) when a face is detected but its
    LBPH distance is above the threshold (i.e. unknown / not confident).
    """
    if threshold is None:
        threshold = settings.FACE_MATCH_THRESHOLD

    results = []
    faces = detect_faces(bgr_image)
    if not faces:
        return results

    if not model_exists():
        for (x, y, w, h, _crop) in faces:
            results.append({'roll_no': None, 'confidence': None,
                             'box': (x, y, w, h), 'matched': False})
        return results

    recognizer, labels_map = load_model()

    for (x, y, w, h, crop) in faces:
        label, distance = recognizer.predict(crop)
        matched = distance <= threshold and label in labels_map
        results.append({
            'roll_no': labels_map.get(label) if matched else None,
            'confidence': round(float(distance), 2),
            'box': (x, y, w, h),
            'matched': matched,
        })
    return results
