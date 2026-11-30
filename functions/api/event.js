/**
 * Cloudflare Pages Function: POST /api/event
 *
 * First-party, cookieless, privacy-preserving product telemetry backed by
 * Cloudflare Workers Analytics Engine (`CED_EVENTS` -> `eced_watchdog_events`).
 *
 * Privacy contract:
 *   - No cookies, no localStorage client IDs, no IP addresses, no User-Agent.
 *   - Strict event allowlist; rejects arbitrary payloads (>1024 bytes).
 *   - Referrer stripped to origin hostname only; search never receives raw query text.
 *   - Coarse geography only (country + region from Cloudflare edge metadata).
 *
 * Analytics Engine schema (shared with `src/eced_watchdog/stats.py`):
 *   indexes: [event]   (per-event sampling key so rare actions stay unsampled)
 *   blobs:
 *     blob1: event     (allowlisted event name)
 *     blob2: page      ("index" | "digest" | "guide")
 *     blob3: filing_id (numeric e-ÇED ID or "")
 *     blob4: province  (uppercase Turkish province name or "")
 *     blob5: stage     (legal stage bucket / filter pill or "")
 *     blob6: detail    (action target / bucket, e.g. "hkt_questions", "0", "card")
 *     blob7: country   (ISO-2 from request.cf.country or "")
 *     blob8: region    (coarse province/state from request.cf.region or "")
 *     blob9: ref_host  (referrer hostname or "direct")
 *   doubles:
 *     double1: 1       (event count; query with SUM(_sample_interval))
 *     double2: value   (optional numeric value, e.g. search result count)
 */

const ALLOWED_EVENTS = new Set([
  "page_view",
  "filter_applied",
  "search_used",
  "digest_opened",
  "official_pdf_clicked",
  "portal_clicked",
  "copy_action",
  "digest_printed",
  "map_interacted",
  "rss_clicked",
  "guide_opened",
  "markdown_downloaded",
]);

const ALLOWED_PAGES = new Set(["index", "digest", "guide"]);

function cleanStr(val, maxLen = 64) {
  if (typeof val !== "string") return "";
  return val.replace(/[\x00-\x1f\x7f]/g, "").trim().slice(0, maxLen);
}

function cleanFilingId(val) {
  const s = cleanStr(String(val ?? ""), 24);
  return /^[0-9A-Za-z_-]{1,24}$/.test(s) ? s : "";
}

function cleanRefHost(val) {
  const s = cleanStr(val, 128).toLowerCase();
  if (!s || s === "direct") return "direct";
  // Accept bare hostname only; strip scheme/path if accidentally passed
  try {
    const host = s.includes("://") ? new URL(s).hostname : s.split("/")[0];
    return /^[a-z0-9.-]{1,128}$/.test(host) ? host : "direct";
  } catch {
    return "direct";
  }
}

export async function onRequestPost({ request, env }) {
  if (!env || !env.CED_EVENTS) {
    return new Response(null, { status: 204 });
  }

  let rawText = "";
  try {
    rawText = await request.text();
  } catch {
    return new Response(null, { status: 400 });
  }

  if (!rawText || rawText.length > 1024) {
    return new Response(null, { status: 400 });
  }

  let payload;
  try {
    payload = JSON.parse(rawText);
  } catch {
    return new Response(null, { status: 400 });
  }

  if (!payload || typeof payload !== "object") {
    return new Response(null, { status: 400 });
  }

  const event = cleanStr(payload.event, 40);
  if (!ALLOWED_EVENTS.has(event)) {
    return new Response(null, { status: 400 });
  }

  const pageRaw = cleanStr(payload.page, 16);
  const page = ALLOWED_PAGES.has(pageRaw) ? pageRaw : "";
  const filingId = cleanFilingId(payload.filing_id);
  const province = cleanStr(payload.province, 40);
  const stage = cleanStr(payload.stage, 40);
  const detail = cleanStr(payload.detail, 48);
  const refHost = cleanRefHost(payload.ref_host);

  const cf = request.cf || {};
  const country = cleanStr(cf.country || "", 8);
  const region = cleanStr(cf.region || "", 48);

  const rawValue = Number(payload.value);
  const value = Number.isFinite(rawValue) && rawValue >= 0 && rawValue <= 100000 ? rawValue : 0;

  env.CED_EVENTS.writeDataPoint({
    indexes: [event],
    blobs: [
      event,
      page,
      filingId,
      province,
      stage,
      detail,
      country,
      region,
      refHost,
    ],
    doubles: [1, value],
  });

  return new Response(null, {
    status: 204,
    headers: { "Cache-Control": "no-store" },
  });
}

export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: { Allow: "POST, OPTIONS" },
  });
}
