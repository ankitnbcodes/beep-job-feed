"""Job-feed API and static website server.

Run with: python app.py
Demo applications are stored locally in data/applications.json and are never
forwarded to employers or exposed via static GET requests.
"""
from __future__ import annotations

from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import threading
from urllib.parse import parse_qs, urlparse
import uuid

from jobfeed.feed import load, normalize_city, search

ROOT = Path(__file__).resolve().parent
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))
JOBS_FILE = ROOT / "data" / "jobs.json"
APPLICATIONS_FILE = ROOT / "data" / "applications.json"
APPLICATIONS_LOCK = threading.Lock()
ALLOWED_STATIC_PATHS = frozenset({
    "/",
    "/index.html",
    "/job.html",
    "/apply.html",
    "/feed-utils.js",
    "/jobs.js",
    "/job.js",
    "/apply.js",
    "/styles.css",
    "/data/jobs.json",
})
BOOLEAN_TRUE = {"true", "1", "yes"}
BOOLEAN_FALSE = {"false", "0", "no"}


class JobRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler serving JSON API endpoints and allowlisted frontend assets."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("directory", str(ROOT))
        super().__init__(*args, **kwargs)

    def _send_json(self, status, payload, head_only=False):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def _handle_jobs_search(self, query_string, head_only=False):
        params = parse_qs(query_string)
        city = params.get("city", [None])[0]
        role = params.get("q", [None])[0]
        flag = params.get("fresher_only", ["true"])[0].strip().casefold()
        if flag not in BOOLEAN_TRUE | BOOLEAN_FALSE:
            self._send_json(400, {"error": "fresher_only must be true or false"}, head_only=head_only)
            return
        try:
            results = search(
                load(JOBS_FILE),
                city=city,
                role_contains=role,
                fresher_only=flag in BOOLEAN_TRUE,
            )
        except (OSError, ValueError, json.JSONDecodeError):
            self._send_json(500, {"error": "Unable to load job data"}, head_only=head_only)
            return
        self._send_json(200, {"count": len(results), "jobs": results}, head_only=head_only)

    def _handle_job_detail(self, path, head_only=False):
        job_id = path[len("/jobs/"):]
        if not job_id or "/" in job_id:
            self._send_json(404, {"error": "Job not found"}, head_only=head_only)
            return
        try:
            job = next((item for item in load(JOBS_FILE) if str(item.get("id")) == job_id), None)
        except (OSError, ValueError, json.JSONDecodeError):
            self._send_json(500, {"error": "Unable to load job data"}, head_only=head_only)
            return
        if job is None:
            self._send_json(404, {"error": "Job not found"}, head_only=head_only)
            return
        normalized = dict(job, city=normalize_city(job["city"])) if "city" in job else dict(job)
        self._send_json(200, {"job": normalized}, head_only=head_only)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/jobs":
            self._handle_jobs_search(parsed.query)
            return
        if parsed.path.startswith("/jobs/"):
            self._handle_job_detail(parsed.path)
            return
        if parsed.path in ALLOWED_STATIC_PATHS:
            super().do_GET()
            return
        self._send_json(404, {"error": "Not found"})

    def do_HEAD(self):
        parsed = urlparse(self.path)
        if parsed.path == "/jobs":
            self._handle_jobs_search(parsed.query, head_only=True)
            return
        if parsed.path.startswith("/jobs/"):
            self._handle_job_detail(parsed.path, head_only=True)
            return
        if parsed.path in ALLOWED_STATIC_PATHS:
            super().do_HEAD()
            return
        self._send_json(404, {"error": "Not found"}, head_only=True)

    def do_POST(self):
        if urlparse(self.path).path != "/applications":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 20_000:
                self._send_json(413, {"error": "Request body must be between 1 and 20000 bytes"})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "Invalid JSON request"})
            return

        name = str(payload.get("full_name", "")).strip()
        email = str(payload.get("email", "")).strip()
        phone = str(payload.get("phone", "")).strip()
        resume_url = str(payload.get("resume_url", "")).strip()
        cover_note = str(payload.get("cover_note", "")).strip()
        job_id = str(payload.get("job_id", "")).strip()

        if not name or len(name) > 100:
            self._send_json(400, {"error": "Full name is required (maximum 100 characters)"})
            return
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email) or len(email) > 254:
            self._send_json(400, {"error": "A valid email address is required"})
            return
        if not re.fullmatch(r"[0-9+() .-]{8,20}", phone):
            self._send_json(400, {"error": "A valid phone number is required"})
            return
        if len(resume_url) > 500 or (resume_url and not resume_url.startswith(("https://", "http://"))):
            self._send_json(400, {"error": "Resume link must be a valid HTTP(S) URL"})
            return
        if len(cover_note) > 1500:
            self._send_json(400, {"error": "Introduction must be 1500 characters or fewer"})
            return

        try:
            jobs = load(JOBS_FILE)
        except (OSError, ValueError, json.JSONDecodeError):
            self._send_json(500, {"error": "Unable to load job data"})
            return
        job = next((item for item in jobs if str(item.get("id")) == job_id), None)
        if job is None:
            self._send_json(400, {"error": "The selected job does not exist"})
            return

        application_id = "APP-" + uuid.uuid4().hex[:10].upper()
        record = {
            "application_id": application_id,
            "job_id": job_id,
            "full_name": name,
            "email": email,
            "phone": phone,
            "resume_url": resume_url,
            "cover_note": cover_note,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            with APPLICATIONS_LOCK:
                APPLICATIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
                existing = []
                if APPLICATIONS_FILE.exists():
                    existing = json.loads(APPLICATIONS_FILE.read_text(encoding="utf-8"))
                    if not isinstance(existing, list):
                        existing = []
                existing.append(record)
                APPLICATIONS_FILE.write_text(json.dumps(existing, indent=2), encoding="utf-8")
        except (OSError, ValueError, json.JSONDecodeError):
            self._send_json(500, {"error": "Could not save demo application"})
            return

        self._send_json(201, {
            "ok": True,
            "application_id": application_id,
            "message": "Demo application saved locally; it was not sent to the employer.",
        })

    def log_message(self, fmt, *args):
        # Omit request bodies and personal applicant fields from console logs.
        print("%s - %s" % (self.address_string(), fmt % args))


def main():
    """Start the multi-threaded job-feed HTTP server."""
    server = ThreadingHTTPServer((HOST, PORT), JobRequestHandler)
    print(f"Beep Launchpad website and API listening on {HOST}:{PORT}")
    print(f"Open http://127.0.0.1:{PORT}/ on this machine")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
