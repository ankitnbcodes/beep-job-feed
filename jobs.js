const jobsContainer = document.querySelector("#jobs");
const searchInput = document.querySelector("#search");
const citySelect = document.querySelector("#city");
const countLabel = document.querySelector("#count");

const { normalizeCity, fresherFeed, escapeHtml } = window.JobFeedUtils;
let fresherJobs = [];

function render() {
  const query = searchInput.value.trim().toLowerCase();
  const selectedCity = citySelect.value.toLowerCase();
  const visible = fresherJobs.filter((job) => {
    const matchesCity = !selectedCity || normalizeCity(job.city).toLowerCase() === selectedCity;
    const matchesQuery = !query || `${job.title || ""} ${job.company || ""}`.toLowerCase().includes(query);
    return matchesCity && matchesQuery;
  });

  countLabel.textContent = `${visible.length} ${visible.length === 1 ? "job" : "jobs"} found`;
  if (!visible.length) {
    jobsContainer.innerHTML =
      '<div class="state"><strong>No matching jobs yet</strong>Try another keyword or choose a different city.</div>';
    return;
  }

  jobsContainer.innerHTML = visible
    .map(
      (job) => `
      <article class="job">
        <div class="job-top">
          <div>
            <div class="company">${escapeHtml(job.company)}</div>
            <h3>${escapeHtml(job.title)}</h3>
          </div>
          <span class="tag">Fresher friendly</span>
        </div>
        <div class="meta">
          <span>⌖ ${escapeHtml(normalizeCity(job.city))}</span>
          <span>◷ ${escapeHtml(job.experience || "Not specified")}</span>
        </div>
        <div class="job-bottom">
          <span class="posted">Posted ${escapeHtml(job.posted_on || "Date unavailable")}</span>
          <a class="btn" href="./job.html?id=${encodeURIComponent(job.id)}">View job</a>
        </div>
      </article>`
    )
    .join("");
}

async function fetchFresherJobs() {
  // Prefer the backend API when served by app.py; fall back to static JSON on CDNs.
  try {
    const apiRes = await fetch("./jobs");
    const contentType = apiRes.headers.get("content-type") || "";
    if (apiRes.ok && contentType.includes("application/json")) {
      const payload = await apiRes.json();
      if (payload && Array.isArray(payload.jobs)) {
        return payload.jobs.map((job) => ({ ...job, city: normalizeCity(job.city) }));
      }
    }
  } catch {
    // Static hosts won't expose /jobs; proceed to ./data/jobs.json fallback.
  }

  const staticRes = await fetch("./data/jobs.json");
  if (!staticRes.ok) {
    throw new Error(`Could not load jobs (${staticRes.status})`);
  }
  const jobs = await staticRes.json();
  return fresherFeed(jobs);
}

async function init() {
  try {
    fresherJobs = await fetchFresherJobs();
    const cities = [...new Set(fresherJobs.map((job) => normalizeCity(job.city)).filter(Boolean))].sort();
    for (const city of cities) {
      const option = document.createElement("option");
      option.value = city;
      option.textContent = city;
      citySelect.append(option);
    }
    render();
  } catch (error) {
    countLabel.textContent = "Feed unavailable";
    jobsContainer.innerHTML =
      `<div class="state"><strong>We couldn't load the job feed</strong>${escapeHtml(error.message)}</div>`;
  }
}

searchInput.addEventListener("input", render);
citySelect.addEventListener("change", render);
init();
