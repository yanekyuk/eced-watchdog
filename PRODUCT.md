# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Primary user:** Environmental lawyers (baro çevre hukuku komisyonları, independent administrative-law practitioners) and TMMOB / professional chamber reviewers in Türkiye.
- **Situation:** Monitoring newly posted Ministry of Environment, Urbanization, and Climate Change (*Çevre, Şehircilik ve İklim Değişikliği Bakanlığı*) e-ÇED filings across 81 provinces under unforgiving statutory clocks — 10 calendar days for *Madde 14 askı* comments and HKT advance notice, and 30 calendar days under **İYUK Madde 20/A** (*İvedi Yargılama Usulü*, which administrative complaints under İYUK m. 11 do not pause).
- **Core job:** Triage which filings have imminent statutory deadlines, inspect page-cited technical flaws and Circular `2009/7` revisions across 300–900 page PTD/ÇED PDFs, verify spatial/ecological omissions (e.g. Law 3573 olive groves within 3 km, nearby water bodies), and export or copy courtroom-ready references for petitions, HKT minutes, or *bilirkişi* discipline requests.

**Secondary users:**
- Environmental scientists and technical experts conducting selective 1–2 hour asynchronous audits of specific PDF digests.
- Independent journalists, municipal environmental units, and local residents tracking filings in their own province or district (including on phones during HKT meetings or site visits).

## Product Purpose

**Türkiye e-ÇED İzleme Platformu** (`ced.yanekyuk.com`) turns an opaque, JSF-paginated government announcement table and 50–180 MB official PDFs into an immediately triagable, verifiable public legal-technical archive across all 81 provinces of Türkiye.

Success means a lawyer or chamber reviewer can open the site, spot every live 10-day or 30-day statutory clock in seconds, verify whether a filing has been silently revised or re-submitted under Circular `2009/7`, read exact PDF page citations and 3 km GIS omission signals, and print or copy a neutral, court-defensible briefing without wading through hundreds of raw PDF pages first.

## Positioning

Unlike raw portal mirrors, news alerts, or activist campaign trackers, `eced-watchdog` combines four verifiable mechanisms in one open-source, zero-login public archive:
1. **Deterministic legal deadline engine:** Statutory clocks (`İYUK m. 20/A`, `Madde 14 askı`, parsed HKT/İDK dates) are computed deterministically — never delegated to an LLM.
2. **Cryptographic revision & Circular `2009/7` diffing:** Immutable SHA-256 PDF snapshots (`v1`, `v2`, …), automated `v1 → v2` diffs (page delta, consulting-firm switches, coordinate shifts in meters, added/removed legal-ecological terms), portal `change_log` tracking, and same-district cross-filing linkage (*proje parçalama* / re-filing detection).
3. **External 3 km GIS omission verification:** OpenStreetMap/Overpass spatial checks detect *omissions by silence* (olive groves under Law 3573, streams, wetlands, protected areas, and nearby settlements present within 3 km of extracted coordinates but absent from the PDF text).
4. **Danıştay-grounded, page-cited pre-digests:** Every extracted figure and synthesis point traces to an official Ministry filing ID and exact PDF page number (`[s. N]`), structured around Danıştay's 7 annulment grounds and *bilirkişi* disciplines.

## Operating Context

- **Three public web surfaces** generated statically by Python (`src/eced_watchdog/site.py`) into `docs/` and deployed via Cloudflare Workers Static Assets (`ced.yanekyuk.com`) with GitHub Pages compatibility:
  1. **Registry & Map Dashboard (`docs/index.html`)** — urgency-sorted 81-province filing list, synced interactive Leaflet map (OpenStreetMap tiles), full-text search, province dropdown with counts, legal-stage filters (`İYUK 20/A`, `Madde 14 Askı`, `HKT/İDK`, `Karar Öncesi`, `İptal/İade`), and revision/lifecycle filter.
  2. **Per-Filing Dossier (`docs/digests/<id>.html` + raw `.md`)** — page-cited summary, statutory clock banner, Leaflet site map with 3 km Law 3573 ring and OSM feature pins, document integrity & revision/lifecycle panel (SHA-256, `v1 → v2` diffs, related filings), agency opinion & companion-permit signals, copyable HKT/court questions, and `@media print` court briefing output.
  3. **Legal & Methodological Guide (`docs/rehber.html`)** — formal Turkish reference on e-ÇED stages, *dava ehliyeti*, Circular `2009/7`, and the 2019–2026 precedent case audit table.
- **Syndication & first-party telemetry:** Valid RSS 2.0 feed (`docs/feed.xml`) and cookie-free, privacy-first aggregate Cloudflare Workers Analytics Engine events (`worker.js` → `POST /api/event`).
- **Physical & field contexts:** Desktop legal research, black-and-white / PDF printing for court files and chamber meetings, and mobile lookups in the field during HKT meetings or site inspections.

## Capabilities and Constraints

- **Architecture:** Vanilla static HTML, CSS, and JS emitted from `src/eced_watchdog/site.py` (no React/Next.js/Tailwind build pipeline). Interactive maps use Leaflet `1.9.4` + OpenStreetMap tiles.
- **Typography asset constraint:** Self-hosted `.woff2` web fonts bundled under `docs/assets/` are approved so typography has full Turkish glyph coverage (`ç ğ ı İ ö ş ü`) with zero third-party font CDN requests.
- **Hard functional commitments:**
  - Courtroom-ready `@media print` styling for digests and guides.
  - Responsive mobile usability for field checks (HKT meetings, site visits).
  - Preserved light + dark theme toggle (`prefers-color-scheme` + explicit `[data-theme]` switch).
  - Zero cookies, zero third-party trackers, zero login walls.
  - Offline-rebuildable from `data/` via `uv run eced-watch --skip-fetch --skip-digests`.
- **Epistemic & legal guardrails:** Every claim traces to an official e-ÇED filing ID and PDF page number; statutory countdowns carry a plain disclaimer that they are informational aids and must be verified by counsel.

## Brand Commitments

- **Public name:** **Türkiye e-ÇED İzleme Platformu** (short header label: `Türkiye e-ÇED İzleme`).
- **Voice & posture:** Formal, calm, publication-grade institutional Turkish. Strictly factual and non-activist so baro commissions, chambers, scientists, and journalists can cite and print pages directly without partisan friction or professional exposure.
- **Anti-reference:** The incumbent visual treatment (generic Tailwind/Untitled-UI blue/violet palette, `Inter` monoculture, rounded drop-shadow SaaS cards with colored left accent stripes, pill overload) is explicitly rejected as generic LLM cliché and marked for full visual replacement.

## Evidence on Hand

- Live production data in `data/filings.json`, `data/revisions.json`, `data/gis_cache.json`, and `data/digests/*_analysis.json` (hundreds of nationwide filings across 50+ active provinces, exact PDF coordinates, GIS-verified sites, and live Circular `2009/7` / proximity detections).
- Real generated static outputs in `docs/index.html`, `docs/rehber.html`, `docs/digests/*.html`, and `docs/feed.xml`.
- Unit test suites in `tests/` (`uv run python -m unittest discover -s tests -v`).
- **Absences not to fabricate:** Never invent user testimonials, endorsement logos from Baro/TMMOB/EGEÇEP, case counts beyond live `data/`, or legal guarantees.

## Product Principles

1. **Statutory urgency leads.** Active 10-day and 30-day clocks are never buried beneath decoration, marketing copy, or low-urgency notices.
2. **Institutional credibility over persuasion.** Every surface reads like verifiable public legal-technical documentation, never a startup landing page or activist campaign.
3. **Verifiable provenance at a glance.** Filing IDs, upload timestamps, SHA-256 fingerprints, coordinates, and `[s. N]` page citations stay crisp, scannable, and copy/print-ready.
4. **Information density with calm hierarchy.** Optimize first for lawyers and chamber reviewers scanning dozens of filings; earn every pixel without box-on-box card clutter.
5. **Screen, field, and paper parity.** Desktop triage, mobile HKT field reference, dark-room reading, and `@media print` court dossiers belong to one coherent system.

## Accessibility & Inclusion

- High-contrast readability across light mode, dark mode, and grayscale/paper print output (WCAG AA minimum; AAA target for body prose and statutory deadlines).
- Full Turkish diacritic legibility (`ç ğ ı İ ö ş ü`) at small metadata sizes and in tabular numerals.
- Keyboard-navigable filters, map-list controls, skip links, and clear focus states without relying on color alone to signal legal urgency or revision status.
