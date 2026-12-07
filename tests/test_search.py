from jobfeed.feed import load, min_years, normalize_city, search


def test_search_filters_city_and_role_and_sorts_newest_first():
    jobs = [
        {"company": "A", "title": "Data Analyst", "city": "PUNE", "experience": "0-2 yrs", "posted_on": "2026-01-01"},
        {"company": "B", "title": "Data Analyst Intern", "city": "Pune", "experience": "Internship", "posted_on": "2026-02-01"},
        {"company": "C", "title": "Senior Analyst", "city": "Delhi", "experience": "5+ years", "posted_on": "2026-03-01"},
    ]
    result = search(jobs, city="pune", role_contains="analyst")
    assert [job["company"] for job in result] == ["B", "A"]


def test_search_can_include_non_fresher_roles():
    jobs = [
        {"company": "A", "title": "Senior Analyst", "city": "Delhi", "experience": "5+ years", "posted_on": "2026-03-01"},
        {"company": "B", "title": "Analyst", "city": "Delhi", "experience": "Fresher", "posted_on": "2026-02-01"},
    ]
    result = search(jobs, fresher_only=False)
    assert len(result) == 2
    assert result[0]["company"] == "A"


def test_search_matches_city_aliases_and_integer_min_years():
    assert min_years("0-2 yrs") == 0 and isinstance(min_years("0-2 yrs"), int)
    assert min_years("1-3 years") == 1 and isinstance(min_years("1-3 years"), int)
    assert min_years("0 to 1 year") == 0
    assert normalize_city("  NAVI   MUMBAI ") == "Mumbai"

    jobs = load()
    bengaluru_jobs = search(jobs, city="bangalore")
    assert len(bengaluru_jobs) > 0
    assert all(job["city"] == "Bengaluru" for job in bengaluru_jobs)
    dates = [job["posted_on"] for job in bengaluru_jobs]
    assert dates == sorted(dates, reverse=True)
