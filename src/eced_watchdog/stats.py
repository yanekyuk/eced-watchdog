"""Terminal analytics CLI (`eced-stats`) for Cloudflare Workers Analytics Engine."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import error as urllib_error
from urllib import request as urllib_request

DEFAULT_DATASET = "eced_watchdog_events"
DATASET_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")

HIGH_SIGNAL_EVENTS = (
    "copy_action",
    "digest_printed",
    "official_pdf_clicked",
    "markdown_downloaded",
    "digest_opened",
    "portal_clicked",
    "filter_applied",
    "search_used",
    "map_interacted",
    "rss_clicked",
    "guide_opened",
)


def validate_dataset(name: str) -> str:
    if not DATASET_RE.match(name):
        raise ValueError(f"Invalid dataset name: {name!r}")
    return name


def build_queries(dataset: str, days: int) -> dict[str, str]:
    """Return sampling-aware Cloudflare Workers Analytics Engine SQL queries."""
    ds = validate_dataset(dataset)
    if not (1 <= days <= 90):
        raise ValueError("days must be between 1 and 90 (Workers Analytics Engine retention limit)")
    window = f"timestamp >= NOW() - INTERVAL '{days}' DAY"

    return {
        "events": (
            f"SELECT blob1 AS event, blob2 AS page, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} GROUP BY event, page ORDER BY n DESC LIMIT 100"
        ),
        "filings": (
            f"SELECT blob3 AS filing_id, blob1 AS event, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} AND blob3 != '' "
            f"GROUP BY filing_id, event ORDER BY n DESC LIMIT 200"
        ),
        "provinces": (
            f"SELECT blob4 AS province, blob1 AS event, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} AND blob4 != '' "
            f"GROUP BY province, event ORDER BY n DESC LIMIT 200"
        ),
        "actions": (
            f"SELECT blob1 AS event, blob5 AS stage, blob6 AS detail, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} "
            f"AND blob1 IN ('filter_applied','copy_action','map_interacted','search_used','rss_clicked','guide_opened') "
            f"GROUP BY event, stage, detail ORDER BY n DESC LIMIT 40"
        ),
        "referrers": (
            f"SELECT blob9 AS ref_host, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} AND blob1 = 'page_view' "
            f"GROUP BY ref_host ORDER BY n DESC LIMIT 15"
        ),
        "regions": (
            f"SELECT blob7 AS country, blob8 AS region, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} AND blob1 = 'page_view' "
            f"GROUP BY country, region ORDER BY n DESC LIMIT 15"
        ),
        "daily": (
            f"SELECT intDiv(toUInt32(timestamp), 86400) * 86400 AS day_ts, "
            f"blob1 AS event, SUM(_sample_interval) AS n "
            f"FROM {ds} WHERE {window} "
            f"GROUP BY day_ts, event ORDER BY day_ts ASC LIMIT 1000"
        ),
    }


def query_sql(account_id: str, api_token: str, sql: str, timeout: float = 20.0) -> list[dict[str, Any]]:
    """Execute one SQL query against Cloudflare Workers Analytics Engine."""
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/analytics_engine/sql"
    req = urllib_request.Request(
        url,
        data=sql.encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "text/plain; charset=utf-8",
            "User-Agent": "eced-stats/0.5",
        },
        method="POST",
    )
    try:
        with urllib_request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib_error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Cloudflare SQL API error ({exc.code}): {body}") from exc
    payload = json.loads(raw)
    if isinstance(payload, dict) and "data" in payload:
        return list(payload["data"])
    raise RuntimeError(f"Unexpected Cloudflare SQL API response: {payload!r}")


def load_filing_lookup(root: Path) -> dict[str, dict[str, str]]:
    """Map filing_id -> {province, district, title} from local data/filings.json if available."""
    path = root / "data" / "filings.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    records = raw.get("filings") if isinstance(raw, dict) else raw
    if not isinstance(records, list):
        return {}
    lookup: dict[str, dict[str, str]] = {}
    for f in records:
        docs = f.get("documents") or []
        fid = str(docs[0].get("filing_id") or "") if docs else ""
        if fid and fid not in lookup:
            lookup[fid] = {
                "province": str(f.get("province") or ""),
                "district": str(f.get("district") or ""),
                "title": str(f.get("project_name") or ""),
            }
    return lookup


def _as_int(val: Any) -> int:
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return 0


def summarize_results(
    results: dict[str, list[dict[str, Any]]],
    filing_lookup: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Aggregate raw Analytics Engine rows into structured summary metrics."""
    lookup = filing_lookup or {}

    event_totals: dict[str, int] = defaultdict(int)
    page_views: dict[str, int] = defaultdict(int)
    for row in results.get("events", []):
        ev = str(row.get("event") or "")
        pg = str(row.get("page") or "")
        n = _as_int(row.get("n"))
        event_totals[ev] += n
        if ev == "page_view":
            page_views[pg or "unknown"] += n

    total_pv = event_totals.get("page_view", 0)
    digest_pv = page_views.get("digest", 0)
    pdf_clicks = event_totals.get("official_pdf_clicked", 0)
    copy_actions = event_totals.get("copy_action", 0)
    prints = event_totals.get("digest_printed", 0)

    filing_map: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in results.get("filings", []):
        fid = str(row.get("filing_id") or "")
        ev = str(row.get("event") or "")
        n = _as_int(row.get("n"))
        if fid:
            filing_map[fid][ev] += n

    top_filings: list[dict[str, Any]] = []
    for fid, evs in filing_map.items():
        score = (
            evs.get("page_view", 0)
            + evs.get("digest_opened", 0)
            + evs.get("official_pdf_clicked", 0) * 2
            + (evs.get("copy_action", 0) + evs.get("digest_printed", 0)) * 3
        )
        meta = lookup.get(fid, {})
        top_filings.append(
            {
                "filing_id": fid,
                "province": meta.get("province", ""),
                "district": meta.get("district", ""),
                "title": meta.get("title", ""),
                "views": evs.get("page_view", 0),
                "opens": evs.get("digest_opened", 0),
                "pdf_clicks": evs.get("official_pdf_clicked", 0),
                "copies": evs.get("copy_action", 0),
                "prints": evs.get("digest_printed", 0),
                "score": score,
            }
        )
    top_filings.sort(key=lambda r: (r["score"], r["views"]), reverse=True)

    prov_map: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for row in results.get("provinces", []):
        p = str(row.get("province") or "")
        ev = str(row.get("event") or "")
        n = _as_int(row.get("n"))
        if p:
            prov_map[p][ev] += n

    top_provinces = [
        {
            "province": p,
            "total": sum(evs.values()),
            "filters": evs.get("filter_applied", 0),
            "digest_views": evs.get("page_view", 0),
            "pdf_clicks": evs.get("official_pdf_clicked", 0),
        }
        for p, evs in prov_map.items()
    ]
    top_provinces.sort(key=lambda r: r["total"], reverse=True)

    zero_searches = 0
    total_searches = 0
    action_details: list[dict[str, Any]] = []
    for row in results.get("actions", []):
        ev = str(row.get("event") or "")
        stage = str(row.get("stage") or "")
        detail = str(row.get("detail") or "")
        n = _as_int(row.get("n"))
        if ev == "search_used":
            total_searches += n
            if detail == "0":
                zero_searches += n
        action_details.append({"event": ev, "stage": stage, "detail": detail, "n": n})

    daily_map: dict[str, dict[str, int]] = defaultdict(lambda: {"page_views": 0, "actions": 0})
    for row in results.get("daily", []):
        ts = _as_int(row.get("day_ts"))
        day = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d") if ts > 0 else "unknown"
        ev = str(row.get("event") or "")
        n = _as_int(row.get("n"))
        if ev == "page_view":
            daily_map[day]["page_views"] += n
        else:
            daily_map[day]["actions"] += n

    daily = [{"date": d, **daily_map[d]} for d in sorted(daily_map)]

    return {
        "overview": {
            "page_views": total_pv,
            "index_views": page_views.get("index", 0),
            "digest_views": digest_pv,
            "guide_views": page_views.get("guide", 0),
            "high_signal_actions": sum(event_totals.get(e, 0) for e in HIGH_SIGNAL_EVENTS),
            "official_pdf_clicks": pdf_clicks,
            "copy_actions": copy_actions,
            "digest_prints": prints,
            "digest_to_pdf_pct": round((pdf_clicks / digest_pv) * 100, 1) if digest_pv else 0.0,
            "digest_to_copy_or_print_pct": round(((copy_actions + prints) / digest_pv) * 100, 1) if digest_pv else 0.0,
            "searches": total_searches,
            "zero_result_searches": zero_searches,
        },
        "events": sorted(
            [{"event": k, "n": v} for k, v in event_totals.items()],
            key=lambda r: r["n"],
            reverse=True,
        ),
        "top_filings": top_filings[:15],
        "top_provinces": top_provinces[:15],
        "action_details": action_details[:20],
        "referrers": [
            {"ref_host": str(r.get("ref_host") or "direct"), "n": _as_int(r.get("n"))}
            for r in results.get("referrers", [])
        ],
        "regions": [
            {
                "country": str(r.get("country") or ""),
                "region": str(r.get("region") or ""),
                "n": _as_int(r.get("n")),
            }
            for r in results.get("regions", [])
        ],
        "daily": daily,
    }


def format_report(summary: dict[str, Any], days: int, dataset: str) -> str:
    """Format a compact, scannable plain-text terminal report."""
    ov = summary["overview"]
    lines: list[str] = []
    lines.append(f"eced-watchdog analytics · last {days}d · dataset={dataset}")
    lines.append("=" * 68)
    lines.append(
        f"Page views : {ov['page_views']} "
        f"(index={ov['index_views']}, digest={ov['digest_views']}, guide={ov['guide_views']})"
    )
    lines.append(
        f"Actions    : {ov['high_signal_actions']} "
        f"(PDF={ov['official_pdf_clicks']}, copy={ov['copy_actions']}, print={ov['digest_prints']})"
    )
    lines.append(
        f"Conversion : digest->PDF {ov['digest_to_pdf_pct']}% · "
        f"digest->copy/print {ov['digest_to_copy_or_print_pct']}% · "
        f"zero-hit searches {ov['zero_result_searches']}/{ov['searches']}"
    )

    if summary["daily"]:
        lines.append("\nDaily trend")
        lines.append("-" * 68)
        for d in summary["daily"]:
            bar = "#" * min(30, max(1, d["page_views"])) if d["page_views"] else ""
            lines.append(f"  {d['date']}  pv={d['page_views']:<5} act={d['actions']:<5} {bar}")

    if summary["events"]:
        lines.append("\nEvents")
        lines.append("-" * 68)
        for row in summary["events"]:
            lines.append(f"  {row['event']:<24} {row['n']:>6}")

    if summary["top_filings"]:
        lines.append("\nTop filings (views / pdf / copy / print)")
        lines.append("-" * 68)
        for f in summary["top_filings"][:10]:
            loc = f"{f['province']}/{f['district']}" if f["province"] else "—"
            title = (f["title"][:42] + "…") if len(f["title"]) > 43 else (f["title"] or "")
            lines.append(
                f"  #{f['filing_id']:<7} v={f['views']:<3} pdf={f['pdf_clicks']:<3} "
                f"cp={f['copies']:<2} pr={f['prints']:<2} {loc} {title}"
            )

    if summary["top_provinces"]:
        lines.append("\nTop provinces")
        lines.append("-" * 68)
        for p in summary["top_provinces"][:10]:
            lines.append(
                f"  {p['province']:<16} total={p['total']:<5} "
                f"filters={p['filters']:<4} digests={p['digest_views']:<4} pdf={p['pdf_clicks']:<4}"
            )

    if summary["action_details"]:
        lines.append("\nTop filters & interaction details")
        lines.append("-" * 68)
        for a in summary["action_details"][:12]:
            meta = " · ".join(x for x in (a["stage"], a["detail"]) if x) or "—"
            lines.append(f"  {a['event']:<18} {meta:<36} {a['n']:>5}")

    if summary["referrers"] or summary["regions"]:
        lines.append("\nReferrers & coarse regions (page views)")
        lines.append("-" * 68)
        if summary["referrers"]:
            refs = ", ".join(f"{r['ref_host']} ({r['n']})" for r in summary["referrers"][:8])
            lines.append(f"  Referrers : {refs}")
        if summary["regions"]:
            regs = ", ".join(
                f"{r['country'] or '?'}/{r['region'] or '?'} ({r['n']})"
                for r in summary["regions"][:8]
            )
            lines.append(f"  Regions   : {regs}")

    return "\n".join(lines)


def _load_dotenv_fallback(root: Path) -> dict[str, str]:
    env_file = root / ".env"
    if not env_file.exists():
        return {}
    out: dict[str, str] = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="eced-stats",
        description="Query Cloudflare Workers Analytics Engine for eced-watchdog usage stats.",
    )
    parser.add_argument("--days", type=int, default=7, help="Lookback window in days (1-90, default: 7)")
    parser.add_argument("--dataset", default=DEFAULT_DATASET, help=f"Analytics Engine dataset (default: {DEFAULT_DATASET})")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Repo root (for enriching filing IDs from data/filings.json)")
    parser.add_argument("--account-id", default=None, help="Cloudflare Account ID (or env CLOUDFLARE_ACCOUNT_ID)")
    parser.add_argument("--token", default=None, help="Cloudflare API Token with Account Analytics:Read (or env CLOUDFLARE_API_TOKEN)")
    parser.add_argument("--sql", default=None, help="Run a single custom SQL query and print JSON rows")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of terminal tables")
    parser.add_argument("--dry-run", action="store_true", help="Print the SQL queries without calling Cloudflare")
    args = parser.parse_args(argv)

    queries = build_queries(args.dataset, args.days)
    if args.dry_run:
        if args.sql:
            print(args.sql)
        else:
            for name, sql in queries.items():
                print(f"-- {name}\n{sql};\n")
        return

    dotenv = _load_dotenv_fallback(args.root)
    account_id = args.account_id or os.environ.get("CLOUDFLARE_ACCOUNT_ID") or dotenv.get("CLOUDFLARE_ACCOUNT_ID")
    api_token = args.token or os.environ.get("CLOUDFLARE_API_TOKEN") or dotenv.get("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        print(
            "Missing credentials. Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN "
            "(API token permission: Account -> Account Analytics -> Read).",
            file=sys.stderr,
        )
        raise SystemExit(2)

    if args.sql:
        rows = query_sql(account_id, api_token, args.sql)
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    results = {name: query_sql(account_id, api_token, sql) for name, sql in queries.items()}
    summary = summarize_results(results, filing_lookup=load_filing_lookup(args.root))
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(format_report(summary, days=args.days, dataset=args.dataset))


if __name__ == "__main__":
    main()
