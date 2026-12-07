"""Job-feed loading, normalization, filtering, and search helpers."""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}
TRACKING_PARAMS = {"fbclid", "gclid", "dclid", "mc_cid", "mc_eid", "ref", "referrer"}


def load(path="data/jobs.json"):
    """Load jobs from JSON, resolving the default relative path from the project root."""
    source = Path(path)
    if not source.is_absolute() and not source.exists():
        source = Path(__file__).resolve().parent.parent / source
    with source.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Jobs data must be a JSON array")
    return data


def normalize_city(city):
    """Normalize city names and aliases without case sensitivity."""
    if city is None:
        return ""
    cleaned = " ".join(str(city).strip().split())
    if not cleaned:
        return ""
    return CITY_ALIASES.get(cleaned.casefold(), cleaned.title())


def min_years(experience):
    """Return the lowest numeric year value; Fresher/Internship means zero."""
    if experience is None:
        return None
    text = str(experience).strip().casefold()
    if not text:
        return None
    if "fresher" in text or "intern" in text:
        return 0
    numbers = re.findall(r"\d+(?:\.\d+)?", text)
    if not numbers:
        return None
    lowest = min(float(number) for number in numbers)
    return int(lowest) if lowest.is_integer() else lowest


def is_fresher(job):
    """A post is fresher-friendly when its minimum experience is at most one year."""
    years = min_years(job.get("experience"))
    return years is not None and years <= 1


def _canonical_url(url):
    """Remove common tracking parameters while preserving meaningful query data."""
    if not url:
        return ""
    try:
        parts = urlsplit(str(url).strip())
        kept = [
            (key, value)
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
            if not key.casefold().startswith("utm_") and key.casefold() not in TRACKING_PARAMS
        ]
        return urlunsplit((
            parts.scheme.casefold(),
            parts.netloc.casefold(),
            parts.path.rstrip("/"),
            urlencode(sorted(kept)),
            "",
        ))
    except ValueError:
        return str(url).strip().casefold()


def dedupe(jobs):
    """Remove duplicate posts using case-insensitive company/title/city identity."""
    seen, output = set(), []
    for job in jobs:
        company = " ".join(str(job.get("company", "")).split()).casefold()
        title = " ".join(str(job.get("title", "")).split()).casefold()
        city = normalize_city(job.get("city")).casefold()
        identity = (company, title, city)
        # Fall back to canonical URL only when the three identity fields are incomplete.
        canonical_url = _canonical_url(job.get("url"))
        key = identity if all(identity) else (("url", canonical_url) if canonical_url else identity)
        if key not in seen:
            seen.add(key)
            output.append(job)
    return output


def fresher_feed(jobs):
    """Return deduplicated fresher jobs with normalized city names."""
    return [
        dict(job, city=normalize_city(job.get("city")))
        for job in dedupe(jobs)
        if is_fresher(job)
    ]


def _posted_date(job):
    """Parse ISO posted date for chronological sorting; missing dates sort last."""
    value = job.get("posted_on")
    if not value:
        return date.min
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return date.min


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs and return deduplicated results sorted newest first."""
    results = fresher_feed(jobs) if fresher_only else [
        dict(job, city=normalize_city(job.get("city"))) for job in dedupe(jobs)
    ]
    if city and str(city).strip():
        wanted_city = normalize_city(city).casefold()
        results = [j for j in results if normalize_city(j.get("city")).casefold() == wanted_city]
    if role_contains and str(role_contains).strip():
        needle = str(role_contains).strip().casefold()
        results = [j for j in results if needle in str(j.get("title", "")).casefold()]
    return sorted(results, key=_posted_date, reverse=True)
