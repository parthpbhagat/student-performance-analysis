import csv
import json
import math
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "student_data_50000.csv"
STATIC_DIR = BASE_DIR / "static"
HOST = "127.0.0.1"
PORT = 8000


MODEL_CONFIG = {
    "weights": [
        10.184505353886697,
        4.838367933739336,
        7.362441841429101,
        6.657181841746575,
        0.162653551224011,
        0.027511618973832294,
    ],
    "intercept": -11.534932773390658,
    "mins": [0.0, 30.0, 20.0, 17.3, 1.8181818181818181, 0.0],
    "maxs": [10.0, 100.0, 100.0, 73.0, 100.0, 2.0],
}


def attendance_category(attendance):
    if attendance < 50:
        return 0
    if attendance < 75:
        return 1
    return 2


def engineered_features(study_hours, attendance, previous_marks):
    performance_score = (study_hours * 0.3) + (attendance * 0.3) + (previous_marks * 0.4)
    study_efficiency = previous_marks / (study_hours + 1)
    return {
        "study_hours": study_hours,
        "attendance": attendance,
        "previous_marks": previous_marks,
        "performance_score": performance_score,
        "study_efficiency": study_efficiency,
        "attendance_cat": attendance_category(attendance),
    }


def normalize(features):
    scaled = []
    ordered = [
        features["study_hours"],
        features["attendance"],
        features["previous_marks"],
        features["performance_score"],
        features["study_efficiency"],
        features["attendance_cat"],
    ]
    for value, minimum, maximum in zip(ordered, MODEL_CONFIG["mins"], MODEL_CONFIG["maxs"]):
        denominator = maximum - minimum
        scaled.append(0 if denominator == 0 else (value - minimum) / denominator)
    return scaled


def sigmoid(value):
    clipped = max(min(value, 50), -50)
    return 1 / (1 + math.exp(-clipped))


def predict_result(study_hours, attendance, previous_marks):
    features = engineered_features(study_hours, attendance, previous_marks)
    scaled = normalize(features)
    score = MODEL_CONFIG["intercept"] + sum(
        weight * value for weight, value in zip(MODEL_CONFIG["weights"], scaled)
    )
    probability = sigmoid(score)
    prediction = 1 if probability >= 0.5 else 0
    return {
        "prediction": prediction,
        "probability": round(probability * 100, 2),
        "features": {
            "performance_score": round(features["performance_score"], 2),
            "study_efficiency": round(features["study_efficiency"], 2),
            "attendance_category": ["Low", "Medium", "High"][features["attendance_cat"]],
        },
    }


def load_dataset():
    rows = []
    with DATASET_PATH.open(newline="", encoding="utf-8") as csvfile:
        for row in csv.DictReader(csvfile):
            rows.append({key: int(value) for key, value in row.items()})
    return rows


DATASET = load_dataset()


def average(values):
    return round(sum(values) / len(values), 2) if values else 0


def build_histogram(rows, key, start, end, step):
    buckets = []
    current = start
    while current <= end:
        label = f"{current}-{min(current + step - 1, end)}"
        values = [row for row in rows if current <= row[key] <= current + step - 1]
        passed = sum(row["result"] for row in values)
        total = len(values)
        buckets.append(
            {
                "label": label,
                "count": total,
                "passRate": round((passed / total) * 100, 2) if total else 0,
            }
        )
        current += step
    return buckets


def build_dashboard_payload():
    study_hours = [row["study_hours"] for row in DATASET]
    attendance = [row["attendance"] for row in DATASET]
    previous_marks = [row["previous_marks"] for row in DATASET]
    passed_students = sum(row["result"] for row in DATASET)
    pass_rate = round((passed_students / len(DATASET)) * 100, 2)

    top_students = sorted(
        DATASET,
        key=lambda row: (
            row["result"],
            row["previous_marks"],
            row["attendance"],
            row["study_hours"],
        ),
        reverse=True,
    )[:8]

    return {
        "summary": {
            "totalStudents": len(DATASET),
            "passRate": pass_rate,
            "avgStudyHours": average(study_hours),
            "avgAttendance": average(attendance),
            "avgPreviousMarks": average(previous_marks),
        },
        "charts": {
            "studyHours": build_histogram(DATASET, "study_hours", 0, 10, 2),
            "attendance": build_histogram(DATASET, "attendance", 30, 100, 10),
            "marks": build_histogram(DATASET, "previous_marks", 20, 100, 10),
        },
        "topStudents": top_students,
        "preview": DATASET[:12],
    }


DASHBOARD_PAYLOAD = build_dashboard_payload()


class AppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def end_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/dashboard":
            self.end_json(DASHBOARD_PAYLOAD)
            return

        if parsed.path == "/api/predict":
            params = parse_qs(parsed.query)
            try:
                study_hours = float(params.get("study_hours", [""])[0])
                attendance = float(params.get("attendance", [""])[0])
                previous_marks = float(params.get("previous_marks", [""])[0])
            except ValueError:
                self.end_json({"error": "Invalid numeric input."}, status=400)
                return

            if not (0 <= study_hours <= 10 and 30 <= attendance <= 100 and 20 <= previous_marks <= 100):
                self.end_json(
                    {
                        "error": (
                            "Use ranges: study_hours 0-10, attendance 30-100, "
                            "previous_marks 20-100."
                        )
                    },
                    status=400,
                )
                return

            self.end_json(predict_result(study_hours, attendance, previous_marks))
            return

        if parsed.path in {"/", "/index.html"}:
            self.path = "/index.html"
        return super().do_GET()


def run():
    server = ThreadingHTTPServer((HOST, PORT), AppHandler)
    print(f"Student performance app running on http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
