import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import app


def run_server():
    server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.JobRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def test_jobs_endpoint_returns_filtered_json(monkeypatch):
    sample = [
        {"company": "A", "title": "Data Analyst", "city": "PUNE", "experience": "0-2 yrs", "posted_on": "2026-01-01"},
        {"company": "B", "title": "Senior Analyst", "city": "Pune", "experience": "5+ years", "posted_on": "2026-02-01"},
    ]
    monkeypatch.setattr(app, "load", lambda path: sample)
    server, thread = run_server()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/jobs?city=Pune&q=analyst") as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["count"] == 1
        assert payload["jobs"][0]["company"] == "A"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_job_detail_endpoint(monkeypatch):
    monkeypatch.setattr(app, "load", lambda path: [{"id": "J1", "title": "Developer", "city": "bangalore"}])
    server, thread = run_server()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/jobs/J1") as response:
            payload = json.loads(response.read().decode("utf-8"))
        assert payload["job"]["title"] == "Developer"
        assert payload["job"]["city"] == "Bengaluru"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_application_submission_saves_demo_record(monkeypatch, tmp_path):
    monkeypatch.setattr(app, "load", lambda path: [{"id": "J1", "title": "Developer"}])
    monkeypatch.setattr(app, "APPLICATIONS_FILE", tmp_path / "applications.json")
    server, thread = run_server()
    body = json.dumps({
        "job_id": "J1", "full_name": "Test Applicant",
        "email": "test@example.com", "phone": "+91 9876543210",
        "resume_url": "https://example.com/resume", "cover_note": "Interested",
    }).encode()
    try:
        request = Request(
            f"http://127.0.0.1:{server.server_port}/applications",
            data=body, headers={"Content-Type": "application/json"}, method="POST",
        )
        with urlopen(request) as response:
            result = json.loads(response.read().decode("utf-8"))
            assert response.status == 201
        saved = json.loads((tmp_path / "applications.json").read_text())
        assert result["application_id"].startswith("APP-")
        assert saved[0]["email"] == "test@example.com"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_application_rejects_invalid_email(monkeypatch):
    monkeypatch.setattr(app, "load", lambda path: [{"id": "J1"}])
    server, thread = run_server()
    body = json.dumps({"job_id": "J1", "full_name": "Applicant", "email": "bad", "phone": "12345678"}).encode()
    try:
        request = Request(
            f"http://127.0.0.1:{server.server_port}/applications",
            data=body, headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            urlopen(request)
            assert False, "Expected HTTP 400"
        except HTTPError as error:
            assert error.code == 400
            payload = json.loads(error.read().decode())
            assert "email" in payload["error"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_private_files_blocked_and_frontend_assets_served(monkeypatch, tmp_path):
    apps_file = tmp_path / "applications.json"
    apps_file.write_text('[{"full_name": "Secret"}]', encoding="utf-8")
    monkeypatch.setattr(app, "APPLICATIONS_FILE", apps_file)
    server, thread = run_server()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/") as response:
            html = response.read().decode("utf-8")
            assert response.status == 200
            assert "feed-utils.js" in html

        for private_path in ("/data/applications.json", "/app.py", "/jobfeed/feed.py"):
            try:
                urlopen(f"http://127.0.0.1:{server.server_port}{private_path}")
                assert False, f"Expected 404 for {private_path}"
            except HTTPError as error:
                assert error.code == 404
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
