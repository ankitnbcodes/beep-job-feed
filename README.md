# Launchpad — Beep Engineering Task

A mobile-first fresher job board with search, city filters, job detail pages, a demo application form, and a Python HTTP API.

## Features
- Fresher-friendly feed from `data/jobs.json` (164 deduplicated fresher postings out of 325 raw records), normalized and sorted newest first.
- Search by role title or company and filter by normalized city (`Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai`, `New Delhi`, `Pune`, `Remote`).
- Dedicated job detail page (`job.html?id=J001`) with a general role overview and source listing link.
- Demo application workflow (`apply.html?id=J001`) with required name, email, and phone validation.
- `GET /jobs`, `GET /jobs/{id}`, `POST /applications`, and allowlisted static frontend assets served by `app.py`.
- `data/applications.json` and Python source files are blocked from static HTTP downloads, and application writes are serialized with a thread lock.

## Requirements
- Python 3.9+ (`pytest` needed only for running tests; runtime server uses only the Python standard library).

## Run locally
```bash
python -m pip install pytest
python -m pytest -q
python app.py
```
Open `http://127.0.0.1:8000/`.

## API endpoints
- `GET /jobs` (supports optional `city`, `q`, and `fresher_only` query params)
- `GET /jobs?city=Pune&q=analyst`
- `GET /jobs/J001`
- `POST /applications` with JSON fields `job_id`, `full_name`, `email`, `phone`, optional `resume_url`, and optional `cover_note`.

## Known demo limits
- Applications are stored locally in `data/applications.json` and are never emailed or delivered to employers.
- The supplied dataset contains no employer-written job descriptions, so detail pages label role summaries as general descriptions rather than verified company requirements.
- Static-only hosts (GitHub Pages, static Vercel/Netlify) serve the job feed and detail pages from `./data/jobs.json`, while demo form submission requires running `python app.py`.

## Deployment
Deploy as a Python web service (for example Render or Railway) using start command `python app.py` and the platform-provided `PORT` environment variable (`Procfile` and `requirements.txt` are included).

See `ISSUE.md` for the original task and `NOTES.md` for the change log.
