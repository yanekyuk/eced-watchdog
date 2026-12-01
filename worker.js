/**
 * Cloudflare Worker entrypoint for `eced-watchdog` (Workers with Static Assets).
 *
 * Static files in `./docs` are served directly by Cloudflare's edge (free & unlimited)
 * without invoking this Worker. Only unmatched routes — specifically `POST /api/event` —
 * reach `fetch()` here.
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

// Checked in memory only to drop crawlers/headless traffic; User-Agent is never stored.
const BOT_UA_RE =
  /bot|crawl|spider|slurp|headless|phantom|selenium|playwright|puppeteer|lighthouse|pagespeed|gtmetrix|pingdom|uptimerobot|statuscake|datadog|bingpreview|facebookexternalhit|meta-external|whatsapp|telegram|twitterbot|discordbot|linkedinbot|slackbot|applebot|yandex|baidu|ahrefs|semrush|mj12|bytespider|gptbot|claudebot|anthropic|perplexity|curl|wget|python-|httpx|aiohttp|urllib|go-http-client|java\/|axios|node-fetch|undici/i;

function isLikelyBot(request) {
  const cf = request.cf || {};
  if (cf.verifiedBot === true) return true;
  if (cf.botManagement && typeof cf.botManagement.score === "number" && cf.botManagement.score < 30) {
    return true;
  }
  const ua = request.headers.get("user-agent") || "";
  if (!ua || BOT_UA_RE.test(ua)) return true;
  const acceptLang = request.headers.get("accept-language") || "";
  if (!acceptLang) return true;
  const origin = request.headers.get("origin");
  if (origin) {
    try {
      if (new URL(origin).origin !== new URL(request.url).origin) return true;
    } catch {
      return true;
    }
  }
  return false;
}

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
  try {
    const host = s.includes("://") ? new URL(s).hostname : s.split("/")[0];
    return /^[a-z0-9.-]{1,128}$/.test(host) ? host : "direct";
  } catch {
    return "direct";
  }
}

export async function handleEventPost(request, env) {
  if (!env || !env.CED_EVENTS) {
    return new Response(null, { status: 204 });
  }
  if (isLikelyBot(request)) {
    return new Response(null, { status: 204, headers: { "Cache-Control": "no-store" } });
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

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/event") {
      if (request.method === "POST") {
        return handleEventPost(request, env);
      }
      if (request.method === "OPTIONS") {
        return new Response(null, {
          status: 204,
          headers: { Allow: "POST, OPTIONS" },
        });
      }
      return new Response(null, { status: 405, headers: { Allow: "POST, OPTIONS" } });
    }
    return new Response("Not Found", { status: 404 });
  },
};
