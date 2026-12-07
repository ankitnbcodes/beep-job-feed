const target = document.querySelector("#detail");
const jobId = new URLSearchParams(location.search).get("id");
const { normalizeCity, escapeHtml, safeExternalUrl } = window.JobFeedUtils;

function roleDescription(title) {
  const lower = String(title || "").toLowerCase();
  if (lower.includes("frontend")) {
    return [
      "Build and improve user-facing web experiences.",
      "Translate product requirements and designs into responsive interfaces.",
      "Collaborate with design and engineering teammates to improve usability and performance.",
    ];
  }
  if (lower.includes("backend")) {
    return [
      "Develop and maintain server-side application features.",
      "Work with APIs, data models and application logic.",
      "Help improve reliability, performance and maintainability.",
    ];
  }
  if (lower.includes("analyst")) {
    return [
      "Collect, organize and interpret information to support business decisions.",
      "Prepare reports, identify patterns and communicate findings.",
      "Work with stakeholders to understand questions and present clear analysis.",
    ];
  }
  if (lower.includes("design")) {
    return [
      "Contribute to clear, accessible and consistent product experiences.",
      "Explore user needs and translate them into practical design solutions.",
      "Collaborate with product and engineering teammates.",
    ];
  }
  return [
    "Contribute to the team's day-to-day work and assigned projects.",
    "Learn the tools and processes used by the team.",
    "Collaborate with colleagues to deliver reliable work.",
  ];
}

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
  if (!staticRes.ok) throw new Error("Unable to load job data");
  const jobs = await staticRes.json();
  return jobs.find((item) => String(item.id) === id) || null;
}

async function init() {
  if (!jobId) {
    target.innerHTML = '<div class="state"><strong>Job not found</strong>No job ID was provided.</div>';
    return;
  }

  try {
    const job = await fetchJobById(jobId);
    if (!job) {
      target.innerHTML = '<div class="state"><strong>Job not found</strong>This listing may no longer be available.</div>';
      return;
    }

    const city = normalizeCity(job.city) || "Location unspecified";
    const bullets = roleDescription(job.title);
    const sourceUrl = safeExternalUrl(job.url);
    const sourceLink = sourceUrl
      ? `<p class="hint">External listing: <a href="${escapeHtml(sourceUrl)}" target="_blank" rel="noopener noreferrer">View source job link</a></p>`
      : "";

    target.innerHTML = `
      <section class="panel">
        <div class="detail-head">
          <div>
            <div class="eyebrow">Fresher opportunity · ${escapeHtml(job.id)}</div>
            <h1>${escapeHtml(job.title)}</h1>
            <div class="detail-company">${escapeHtml(job.company)}</div>
          </div>
          <span class="tag">Fresher friendly</span>
        </div>
        <div class="detail-meta">
          <span class="pill">⌖ ${escapeHtml(city)}</span>
          <span class="pill">◷ ${escapeHtml(job.experience || "Not specified")}</span>
          <span class="pill">Posted ${escapeHtml(job.posted_on || "Date unavailable")}</span>
        </div>
        <div class="detail-layout">
          <article class="detail-content">
            <h2>About this role</h2>
            <p>This listing is provided in the supplied Beep job-feed dataset. The feed does not include an employer-written job description, so the overview below is a general role summary based on the job title, not verified employer-specific requirements.</p>
            <h2>What you may work on</h2>
            <ul>${bullets.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>
            <h2>Before you apply</h2>
            <p>Review the role details and make sure your contact information is accurate. The application form is a demo workflow for this task and does not send your details to the employer.</p>
          </article>
          <aside class="side-card">
            <h3>Ready to apply?</h3>
            <p>Submit your contact details and a short introduction through the demo application form.</p>
            <a class="btn" href="./apply.html?id=${encodeURIComponent(job.id)}">Apply now →</a>
            ${sourceLink}
          </aside>
        </div>
      </section>`;
  } catch (error) {
    target.innerHTML = `<div class="state"><strong>Could not load this job</strong>${escapeHtml(error.message)}</div>`;
  }
}

init();
