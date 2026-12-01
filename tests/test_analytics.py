"""Unit tests for Cloudflare Workers Analytics Engine stats CLI and edge event schema."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from eced_watchdog.stats import build_queries, format_report, summarize_results, validate_dataset


class TestAnalyticsStats(unittest.TestCase):
    def test_validate_dataset_rejects_sql_injection(self) -> None:
        self.assertEqual(validate_dataset("eced_watchdog_events"), "eced_watchdog_events")
        with self.assertRaises(ValueError):
            validate_dataset("events; DROP TABLE x")
        with self.assertRaises(ValueError):
            validate_dataset("123bad")

    def test_build_queries_uses_sample_interval(self) -> None:
        qs = build_queries("eced_watchdog_events", 7)
        self.assertIn("events", qs)
        self.assertIn("filings", qs)
        self.assertIn("daily", qs)
        for name, sql in qs.items():
            self.assertIn("SUM(_sample_interval)", sql, msg=f"{name} must weight by _sample_interval")
            self.assertIn("INTERVAL '7' DAY", sql)

        with self.assertRaises(ValueError):
            build_queries("eced_watchdog_events", 91)

    def test_summarize_and_format_report(self) -> None:
        results = {
            "events": [
                {"event": "page_view", "page": "index", "n": 40},
                {"event": "page_view", "page": "digest", "n": 20},
                {"event": "page_view", "page": "guide", "n": 5},
                {"event": "official_pdf_clicked", "page": "digest", "n": 8},
                {"event": "copy_action", "page": "digest", "n": 3},
                {"event": "digest_printed", "page": "digest", "n": 2},
                {"event": "search_used", "page": "index", "n": 6},
            ],
            "filings": [
                {"filing_id": "58476", "event": "page_view", "n": 12},
                {"filing_id": "58476", "event": "official_pdf_clicked", "n": 5},
                {"filing_id": "58476", "event": "copy_action", "n": 2},
                {"filing_id": "58476", "event": "digest_printed", "n": 1},
            ],
            "provinces": [
                {"province": "İZMİR", "event": "filter_applied", "n": 14},
                {"province": "İZMİR", "event": "page_view", "n": 12},
            ],
            "actions": [
                {"event": "search_used", "stage": "all", "detail": "0", "n": 2},
                {"event": "search_used", "stage": "all", "detail": "1-5", "n": 4},
                {"event": "copy_action", "stage": "iyuk_20a", "detail": "hkt_questions", "n": 3},
            ],
            "referrers": [{"ref_host": "direct", "n": 50}, {"ref_host": "t.co", "n": 15}],
            "regions": [{"country": "TR", "region": "Izmir", "n": 45}],
            "daily": [
                {"day_ts": 1795910400, "event": "page_view", "n": 65},
                {"day_ts": 1795910400, "event": "copy_action", "n": 3},
            ],
        }
        lookup = {
            "58476": {
                "province": "İZMİR",
                "district": "Foça",
                "title": "Jeotermal Reenjeksiyon Kuyusu",
            }
        }
        summary = summarize_results(results, filing_lookup=lookup)
        ov = summary["overview"]
        self.assertEqual(ov["page_views"], 65)
        self.assertEqual(ov["digest_views"], 20)
        self.assertEqual(ov["digest_to_pdf_pct"], 40.0)
        self.assertEqual(ov["digest_to_copy_or_print_pct"], 25.0)
        self.assertEqual(ov["zero_result_searches"], 2)
        self.assertEqual(ov["searches"], 6)
        self.assertEqual(summary["top_filings"][0]["filing_id"], "58476")

        txt = format_report(summary, days=7, dataset="eced_watchdog_events")
        self.assertIn("#58476", txt)
        self.assertIn("İZMİR/Foça", txt)
        self.assertIn("digest->PDF 40.0%", txt)
        self.assertIn("zero-hit searches 2/6", txt)

    def test_edge_worker_validation_in_node(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        fn_path = Path(__file__).resolve().parents[1] / "worker.js"
        script = f"""
import worker from {json.dumps(fn_path.as_uri())};
const written = [];
const env = {{ CED_EVENTS: {{ writeDataPoint: (dp) => written.push(dp) }} }};
function mkReq(path, method, body, cf = {{ country: 'TR', region: 'Izmir' }}, headers = {{ 'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) Gecko/20100101 Firefox/133.0', 'accept-language': 'tr-TR,tr;q=0.9', 'origin': 'https://example.org' }}) {{
  const r = new Request('https://example.org' + path, {{ method, body, headers }});
  r.cf = cf;
  return r;
}}
const ok = await worker.fetch(mkReq('/api/event', 'POST', JSON.stringify({{
  event: 'copy_action',
  page: 'digest',
  filing_id: '58476',
  province: 'İZMİR',
  stage: 'iyuk_20a',
  detail: 'hkt_questions',
  ref_host: 'https://t.co/secret-path?foo=bar',
  value: 1
}})), env);
const curlBot = await worker.fetch(mkReq(
  '/api/event', 'POST', JSON.stringify({{ event: 'page_view', page: 'index' }}),
  {{ country: 'US', region: 'Virginia' }},
  {{ 'user-agent': 'curl/8.7.1', 'accept-language': 'en-US' }}
), env);
const headlessBot = await worker.fetch(mkReq(
  '/api/event', 'POST', JSON.stringify({{ event: 'page_view', page: 'index' }}),
  {{ country: 'US', region: 'Virginia' }},
  {{ 'user-agent': 'Mozilla/5.0 HeadlessChrome/130.0', 'accept-language': 'en-US' }}
), env);
const noLangBot = await worker.fetch(mkReq(
  '/api/event', 'POST', JSON.stringify({{ event: 'page_view', page: 'index' }}),
  {{ country: 'US', region: 'Virginia' }},
  {{ 'user-agent': 'Mozilla/5.0' }}
), env);
const verifiedBot = await worker.fetch(mkReq(
  '/api/event', 'POST', JSON.stringify({{ event: 'page_view', page: 'index' }}),
  {{ country: 'US', region: 'Virginia', verifiedBot: true }}
), env);
const badEvent = await worker.fetch(mkReq('/api/event', 'POST', JSON.stringify({{ event: 'evil_event' }})), env);
const tooBig = await worker.fetch(mkReq('/api/event', 'POST', 'x'.repeat(2000)), env);
const notFound = await worker.fetch(mkReq('/nonexistent', 'GET', null), env);
console.log(JSON.stringify({{
  okStatus: ok.status,
  curlStatus: curlBot.status,
  headlessStatus: headlessBot.status,
  noLangStatus: noLangBot.status,
  verifiedBotStatus: verifiedBot.status,
  badStatus: badEvent.status,
  bigStatus: tooBig.status,
  notFoundStatus: notFound.status,
  written
}}));
"""
        proc = subprocess.run(
            [node, "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["okStatus"], 204)
        self.assertEqual(out["curlStatus"], 204)
        self.assertEqual(out["headlessStatus"], 204)
        self.assertEqual(out["noLangStatus"], 204)
        self.assertEqual(out["verifiedBotStatus"], 204)
        self.assertEqual(out["badStatus"], 400)
        self.assertEqual(out["bigStatus"], 400)
        self.assertEqual(out["notFoundStatus"], 404)
        self.assertEqual(len(out["written"]), 1)
        dp = out["written"][0]
        self.assertEqual(dp["indexes"], ["copy_action"])
        self.assertEqual(dp["blobs"][0], "copy_action")
        self.assertEqual(dp["blobs"][2], "58476")
        self.assertEqual(dp["blobs"][6], "TR")
        self.assertEqual(dp["blobs"][7], "Izmir")
        self.assertEqual(dp["blobs"][8], "t.co")
        self.assertEqual(dp["doubles"], [1, 1])


if __name__ == "__main__":
    unittest.main()
