const jobId = new URLSearchParams(location.search).get("id");
const form = document.querySelector("#application-form");
const message = document.querySelector("#form-message");
const submitButton = document.querySelector("#submit-button");
const summary = document.querySelector("#job-summary");
const { normalizeCity, escapeHtml } = window.JobFeedUtils;

let selectedJob = null;

const backHref = jobId ? `./job.html?id=${encodeURIComponent(jobId)}` : "./";
document.querySelector("#back-link").href = backHref;
document.querySelector("#cancel-link").href = backHref;

async function fetchJobById(id) {
  try {
    const apiRes = await fetch(`./jobs/${encodeURIComponent(id)}`);
    const contentType = apiRes.headers.get("content-type") || "";
    if (apiRes.ok && contentType.includes("application/json")) {
      const payload = await apiRes.json();
      if (payload && payload.job) return payload.job;
    }
    if (apiRes.status === 404 && contentType.includes("application/json")) {
      return null;
    }
  } catch {
    // Fall back to static jobs.json when hosted without the Python API.
  }

  const staticRes = await fetch("./data/jobs.json");
  if (!staticRes.ok) throw new Error("Unable to load job listing.");
  const jobs = await staticRes.json();
  return jobs.find((item) => String(item.id) === id) || null;
}

async function loadJob() {
  try {
    if (!jobId) throw new Error("No job listing selected.");
    selectedJob = await fetchJobById(jobId);
    if (!selectedJob) throw new Error("This job listing could not be found.");
    const city = normalizeCity(selectedJob.city) || "Location unspecified";
    summary.textContent = `Applying for ${selectedJob.title} at ${selectedJob.company} · ${city}`;
  } catch (error) {
    summary.textContent = error.message;
    submitButton.disabled = true;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedJob) return;
  message.textContent = "Submitting…";
  submitButton.disabled = true;

  const data = Object.fromEntries(new FormData(form).entries());
  data.job_id = selectedJob.id;

  try {
    const response = await fetch("./applications", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const contentType = response.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
      throw new Error("Python backend server is required to submit demo applications.");
    }
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "Submission failed");
    }
    document.querySelector("#form-area").innerHTML = `
      <div class="success">
        <h2>Application received ✓</h2>
        <p>Your demo application reference is <strong>${escapeHtml(result.application_id)}</strong>.</p>
        <p>This confirms the local task server accepted the form. It has not been sent to the employer.</p>
        <a class="btn" href="./">Back to job feed</a>
      </div>`;
  } catch (error) {
    message.textContent = `Could not submit: ${error.message}`;
    submitButton.disabled = false;
  }
});

loadJob();
