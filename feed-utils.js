/**
 * Shared job normalization, filtering, deduplication, and escaping helpers.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.JobFeedUtils = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  const CITY_ALIASES = {
    bangalore: "Bengaluru",
    gurgaon: "Gurugram",
    delhi: "New Delhi",
    "navi mumbai": "Mumbai",
  };
  const TRACKING_PARAMS = new Set([
    "fbclid",
    "gclid",
    "dclid",
    "mc_cid",
    "mc_eid",
    "ref",
    "referrer",
  ]);

  function normalizeCity(value) {
    const cleaned = String(value ?? "").trim().replace(/\s+/g, " ");
    if (!cleaned) return "";
    const alias = CITY_ALIASES[cleaned.toLowerCase()];
    if (alias) return alias;
    return cleaned.toLowerCase().replace(/\b\w/g, (char) => char.toUpperCase());
  }

  function minimumYears(experience) {
    const text = String(experience ?? "").trim().toLowerCase();
    if (!text) return null;
    if (text.includes("fresher") || text.includes("intern")) return 0;
    const matches = text.match(/\d+(?:\.\d+)?/g);
    return matches ? Math.min(...matches.map(Number)) : null;
  }

  function isFresher(job) {
    const years = minimumYears(job && job.experience);
    return years !== null && years <= 1;
  }

  function canonicalUrl(rawUrl) {
    const raw = String(rawUrl ?? "").trim();
    if (!raw) return "";
    try {
      const parsed = new URL(raw);
      const kept = [];
      for (const [key, value] of parsed.searchParams.entries()) {
        const lower = key.toLowerCase();
        if (!lower.startsWith("utm_") && !TRACKING_PARAMS.has(lower)) {
          kept.push([key, value]);
        }
      }
      kept.sort((a, b) => (a[0] === b[0] ? a[1].localeCompare(b[1]) : a[0].localeCompare(b[0])));
      const query = new URLSearchParams(kept).toString();
      const cleanPath = parsed.pathname.replace(/\/+$/, "");
      return `${parsed.protocol.toLowerCase()}//${parsed.host.toLowerCase()}${cleanPath}${query ? "?" + query : ""}`;
    } catch {
      return raw.toLowerCase();
    }
  }

  function dedupe(jobs) {
    const seen = new Set();
    const out = [];
    for (const job of jobs) {
      const company = String(job.company ?? "").trim().replace(/\s+/g, " ").toLowerCase();
      const title = String(job.title ?? "").trim().replace(/\s+/g, " ").toLowerCase();
      const city = normalizeCity(job.city).toLowerCase();
      let key;
      if (company && title && city) {
        key = `ctc:${company}|${title}|${city}`;
      } else {
        const urlKey = canonicalUrl(job.url);
        key = urlKey ? `url:${urlKey}` : `ctc:${company}|${title}|${city}`;
      }
      if (!seen.has(key)) {
        seen.add(key);
        out.push(job);
      }
    }
    return out;
  }

  function fresherFeed(jobs) {
    return dedupe(jobs)
      .filter(isFresher)
      .map((job) => ({ ...job, city: normalizeCity(job.city) }))
      .sort((a, b) => String(b.posted_on || "").localeCompare(String(a.posted_on || "")));
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char]));
  }

  function safeExternalUrl(rawUrl) {
    const trimmed = String(rawUrl ?? "").trim();
    if (!trimmed) return "";
    try {
      const parsed = new URL(trimmed);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.href;
      }
    } catch {
      return "";
    }
    return "";
  }

  return {
    normalizeCity,
    minimumYears,
    isFresher,
    canonicalUrl,
    dedupe,
    fresherFeed,
    escapeHtml,
    safeExternalUrl,
  };
});
