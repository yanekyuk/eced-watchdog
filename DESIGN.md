---
name: Türkiye e-ÇED İzleme Platformu
description: Cadastral Hydrography — institutional legal-environmental registry, statutory clock ledger, and print-ready dossier system.
colors:
  aegean-shell: "#14293A"
  aegean-shell-hover: "#1D384E"
  aegean-shell-ink: "#F4F7F8"
  aegean-shell-muted: "#A6BCCB"
  mineral-ground: "#F3F5F6"
  sheet-white: "#FFFFFF"
  recessed-surface: "#EAEFF1"
  hairline: "#D5DDE2"
  hairline-strong: "#AEB9C2"
  ink-primary: "#131B22"
  ink-secondary: "#3B4954"
  ink-muted: "#596875"
  survey-teal: "#0F5C6E"
  survey-teal-deep: "#0B4452"
  survey-teal-tint: "#E8F3F5"
  clock-crimson: "#B91C1C"
  clock-crimson-tint: "#FDF2F2"
  clock-crimson-rule: "#F2B8B5"
  revision-ochre: "#924D07"
  revision-ochre-tint: "#FEF7EC"
  revision-ochre-rule: "#E9C78F"
  watershed-pine: "#146340"
  watershed-pine-tint: "#ECF7F1"
  watershed-pine-rule: "#A7D9BF"
  dark-shell: "#0A131A"
  dark-ground: "#0E171F"
  dark-sheet: "#14212B"
  dark-recessed: "#1B2B38"
  dark-hairline: "#273A4A"
  dark-hairline-strong: "#3B5368"
  dark-ink-primary: "#E6EDF2"
  dark-ink-secondary: "#B4C2CD"
  dark-ink-muted: "#8496A4"
  dark-survey-teal: "#4CC0D4"
  dark-clock-crimson: "#F87171"
  dark-revision-ochre: "#FBBF24"
  dark-watershed-pine: "#4ADE80"
typography:
  display:
    fontFamily: "'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "1.5rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "1.125rem"
    fontWeight: 700
    lineHeight: 1.28
    letterSpacing: "-0.015em"
  title:
    fontFamily: "'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "0.97rem"
    fontWeight: 600
    lineHeight: 1.35
    letterSpacing: "-0.005em"
  body:
    fontFamily: "'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.58
    letterSpacing: "0em"
  prose:
    fontFamily: "'Source Serif 4', Georgia, 'Times New Roman', serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.68
    letterSpacing: "0em"
  label:
    fontFamily: "'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.02em"
  mono:
    fontFamily: "'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace"
    fontSize: "0.8125rem"
    fontWeight: 500
    lineHeight: 1.4
    letterSpacing: "-0.01em"
rounded:
  none: "0px"
  xs: "2px"
  sm: "4px"
  md: "6px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
  2xl: "36px"
components:
  topbar-shell:
    backgroundColor: "{colors.aegean-shell}"
    textColor: "{colors.aegean-shell-ink}"
    height: "52px"
    padding: "0 20px"
  button-primary:
    backgroundColor: "{colors.survey-teal}"
    textColor: "{colors.sheet-white}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "7px 14px"
  button-primary-hover:
    backgroundColor: "{colors.survey-teal-deep}"
    textColor: "{colors.sheet-white}"
  button-secondary:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.ink-primary}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "6px 12px"
  filter-segment:
    backgroundColor: "{colors.recessed-surface}"
    textColor: "{colors.ink-secondary}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "5px 10px"
  filter-segment-active:
    backgroundColor: "{colors.aegean-shell}"
    textColor: "{colors.aegean-shell-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "5px 10px"
  input-field:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.ink-primary}"
    typography: "{typography.body}"
    rounded: "{rounded.xs}"
    padding: "7px 10px"
  docket-row:
    backgroundColor: "{colors.sheet-white}"
    textColor: "{colors.ink-primary}"
    padding: "12px 16px"
  clock-cell-urgent:
    backgroundColor: "{colors.clock-crimson-tint}"
    textColor: "{colors.clock-crimson}"
    typography: "{typography.mono}"
    width: "116px"
    padding: "10px 12px"
  tag-revision:
    backgroundColor: "{colors.revision-ochre-tint}"
    textColor: "{colors.revision-ochre}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "2px 6px"
---

# Design System: Türkiye e-ÇED İzleme Platformu

## Overview

**Creative North Star: "Cadastral Hydrography"**

Drawn from Turkish General Directorate of Mapping (*Harita Genel Müdürlüğü*) 1:25,000 topographic survey sheets and Mediterranean hydrographic charts, this visual system treats public environmental-impact filings as verifiable legal-cartographic evidence rather than SaaS analytics cards. A committed deep Aegean-slate topbar anchors the shell; beneath it, mineral-paper ground and crisp white working sheets hold high-density docket rows, synced Leaflet maps, and courtroom-printable dossiers.

The incumbent Tailwind/Untitled-UI treatment (corporate blue `#175cd3`, SaaS violet `#5925dc`, `Inter` monoculture, uniform `10px` drop-shadow cards with `border-left: 3px` accent stripes, and pill-button soup) is retired completely. Color is disciplined and semantic: the shell carries institutional authority, survey teal carries navigation and actions, crimson is reserved exclusively for active statutory countdowns, and ochre marks Circular `2009/7` revisions and document changes.

**Key Characteristics:**
- **Committed institutional shell:** Deep Aegean-slate topbar (`#14293A`) separates global navigation from working sheets without floating chrome.
- **Flat hairline architecture:** Zero drop-shadow ghost cards and zero one-sided accent stripes; hierarchy comes from `1px` and `2px` rules, crisp typographic contrast, and spatial rhythm.
- **The Statutory Clock Ledger:** Every filing row opens with a fixed-width (`116px`) left countdown column (`09 GÜN · İYUK 20/A`) and a 2px elapsed/remaining statutory bar — triaging court urgency at a glance and fitting ~2x more filings per viewport than stacked cards.
- **Operate + Read + Print parity:** `index.html` operates as a fast legal triage docket; `digests/*.html` and `rehber.html` read like calm, verifiable reference dossiers; `@media print` renders courtroom-ready black-and-white sheets with zero layout shock.

---

## Colors

Cool mineral neutrals grounded by a deep maritime-slate shell, paired with high-contrast legal-state inks that clear WCAG AA/AAA across light mode, dark mode, and print.

### Primary & Shell
- **Aegean Shell** (`#14293A` / dark `#0A131A`): Persistent topbar background, active segmented filter fill, and primary structural framing. Text on shell uses **Aegean Shell Ink** (`#F4F7F8`) and **Aegean Shell Muted** (`#A6BCCB`).
- **Survey Teal** (`#0F5C6E` / hover `#0B4452` / dark `#4CC0D4`): Interactive links, primary buttons, active map-pin highlights, Ek-1 indicators, and focus outlines. Subtle selection surface uses **Survey Teal Tint** (`#E8F3F5`).

### Semantic Legal & Verification States
- **Clock Crimson** (`#B91C1C` / tint `#FDF2F2` / rule `#F2B8B5` / dark `#F87171`): **Reserved exclusively** for active hard statutory deadlines (`İYUK m. 20/A` 30-day window and `Madde 14` 10-day *askı* window) and critical 3 km Law 3573 omission warnings.
- **Revision Ochre** (`#924D07` / tint `#FEF7EC` / rule `#E9C78F` / dark `#FBBF24`): Circular `2009/7` flags, `v1 → v2` PDF revision diffs, portal `change_log` edits, and upcoming HKT/İDK meeting notices.
- **Watershed Pine** (`#146340` / tint `#ECF7F1` / rule `#A7D9BF` / dark `#4ADE80`): Open pre-decision review stages (`Karar Öncesi`) and verified GIS / integrity pass badges.

### Neutral
- **Mineral Ground** (`#F3F5F6` / dark `#0E171F`): Page backdrop behind working sheets and toolbar bands.
- **Sheet White** (`#FFFFFF` / dark `#14212B`): Working docket ledger, map frame, digest reading sheet, and input fields.
- **Recessed Surface** (`#EAEFF1` / dark `#1B2B38`): Table headers, metadata strips, code/hash wells, and inactive filter segments.
- **Hairline** (`#D5DDE2` / dark `#273A4A`) and **Hairline Strong** (`#AEB9C2` / dark `#3B5368`): Row dividers, container edges, input strokes, and hover borders.
- **Ink Primary** (`#131B22` / dark `#E6EDF2`), **Ink Secondary** (`#3B4954` / dark `#B4C2CD`), **Ink Muted** (`#596875` / dark `#8496A4`): All three clear WCAG AA (≥4.5:1) against both `mineral-ground` and `sheet-white`.

### Named Rules
**The Crimson Scarcity Rule.** Clock Crimson (`#B91C1C`) never decorates headings, icons, or expired items. When a lawyer scans 25 rows, crimson must unambiguously mean *a live statutory clock or Law 3573 spatial omission requiring action before expiration*.

**The No-SaaS-Violet Rule.** Purple/violet tokens are permanently retired. Revision history and Circular `2009/7` diffs use Revision Ochre (`#924D07`) paired with explicit text labels (`2009/7`, `v2`, `Δ +14 s.`), never color alone.

---

## Typography

**UI & Heading Font:** `Public Sans` (self-hosted `.woff2` in `docs/assets/fonts/`, fallback `-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`)
**Long-Form Reading Font (Read surfaces only):** `Source Serif 4` (self-hosted `.woff2` in `docs/assets/fonts/`, fallback `Georgia, 'Times New Roman', serif`)
**Technical / Provenance Font:** `JetBrains Mono` (self-hosted `.woff2` in `docs/assets/fonts/`, fallback `ui-monospace, 'SFMono-Regular', Menlo, monospace`)

**Character:** `Public Sans` (created for USWDS public-service systems) delivers crisp, non-startup institutional clarity with unambiguous Turkish diacritics (`ç ğ ı İ ö ş ü`). `Source Serif 4` appears selectively for extended legal/methodology prose on `rehber.html` and digest executive summaries so long reading stays effortless. `JetBrains Mono` is strictly functional — reserved for tabular day counts, filing IDs, coordinates, SHA-256 fingerprints, and `[s. N]` citations.

### Self-Hosted Font Budget (`docs/assets/fonts/`)
Bundle Latin + Latin-Extended (`latin-ext`, required for Turkish `ğ İ ı ş`) subsets only (~110–140 KB total across all weights, zero third-party CDN requests, `font-display: swap`):
- `public-sans-400.woff2`, `public-sans-500.woff2`, `public-sans-600.woff2`, `public-sans-700.woff2`
- `source-serif-4-400.woff2`, `source-serif-4-600.woff2`
- `jetbrains-mono-400.woff2`, `jetbrains-mono-600.woff2`

### Hierarchy
- **Display** (`700`, `1.5rem` / `24px`, `1.2`, `-0.02em`): Page `h1` masthead title (`Türkiye e-ÇED İzleme Platformu`, filing title on digest pages).
- **Headline** (`700`, `1.125rem` / `18px`, `1.28`, `-0.015em`): Major section headers (`h2`) with `2px solid` top rule on digest and guide sections.
- **Title** (`600`, `0.97rem` / `15.5px`, `1.35`, `-0.005em`): Individual filing project titles in the docket ledger and subsection `h3` headings.
- **Body** (`400`, `0.9375rem` / `15px`, `1.58`): UI descriptions, filter labels, compact metadata notes.
- **Prose** (`Source Serif 4`, `400`, `1rem` / `16px`, `1.68`, `max-width: 68ch`): Extended explanatory text in `rehber.html` and narrative audit synthesis blocks in `digests/*.html`.
- **Label** (`600`, `0.75rem` / `12px`, `1.3`, `0.02em`): Table column headers, status tags, filter controls.
- **Mono** (`JetBrains Mono`, `500`, `0.8125rem` / `13px`, `1.4`, `font-variant-numeric: tabular-nums`): Statutory countdowns (`09 GÜN`), filing IDs (`#61354`), dates (`2026-11-30`), UTM/WGS84 coordinates, PDF page citations (`[s. 85]`), and SHA-256 prefixes.

### Named Rules
**The Provenance Mono Rule.** Never set headings or narrative paragraphs in monospace as a "technical costume." Monospace signals machine-verifiable provenance or numeric comparison (`tabular-nums`).

**The No-Kicker Rule.** Headings carry their own weight without decorative uppercase eyebrow labels stacked above them.

---

## Layout

Two surface modes share one visual shell and one `4px` base spacing grid:

### Operate Mode — Registry & Map Dashboard (`docs/index.html`)
- **Container:** `max-width: 1200px`, horizontal padding `20px` desktop / `14px` mobile.
- **Top-to-bottom rhythm:**
  1. **Sticky Aegean Topbar (`52px`):** Brand title + 81-province count indicator on left; clean nav links (`Kayıtlar`, `Rehber`, `RSS`) and Light/Dark toggle on right.
  2. **Compact Telemetry & Orientation Strip:** Single horizontal ruled bar (`border-bottom: 1px solid`) showing live deterministic counts (`Aktif Yasal Süre`, `İYUK 20/A`, `Madde 14 Askı`, `Revizyon / 2009/7`, `Son Güncelleme`) with tabular numerals — replacing the boxed KPI card.
  3. **Collapsible Synced Map Frame:** Full-width (`height: 300px` desktop, `220px` mobile) Leaflet map with muted topographic/OSM presentation, inline legend strip, and collapse toggle directly above the ledger.
  4. **Sticky Filter & Search Bar:** Single compact toolbar housing search input, 81-province `<select>`, segmented legal-stage filters (`Tümü`, `İYUK 20/A`, `Askı`, `HKT/İDK`, `Revizyon`), and expandable secondary filters.
  5. **High-Density Statutory Clock Ledger:** Single white sheet (`border: 1px solid var(--hairline)`) containing flat hairline-separated docket rows (`border-bottom: 1px solid var(--hairline)`). No gaps between boxed cards; hovering a row highlights it subtly (`--recessed-surface`) and links cleanly to map coordinates.
- **Mobile Field Breakpoint (`≤ 720px`):** Fixed left clock column collapses cleanly into a compact top strip inside each docket row (`display: flex; justify-content: space-between`), preserving `44px` minimum tap targets for filters, official PDF links, and digest links during HKT meetings or site visits.

### Read Mode — Filing Dossier (`docs/digests/<id>.html`) & Guide (`docs/rehber.html`)
- **Container:** `max-width: 920px` outer frame (`docs/digests/*.html` and `docs/rehber.html`), with narrative reading columns constrained to **`65–72ch`** for sustained comprehension.
- **Dossier Structure:**
  1. **Breadcrumb & Action Strip:** Back to registry, direct official Ministry PDF link, Markdown download, Print court briefing (`Yazdır / PDF`) button.
  2. **Statutory Status Header:** Filing ID (`#61354`), province/district, Ek-1/Ek-2 status, full title, and high-visibility statutory deadline banner (including explicit İYUK m. 11 non-tolling notice when `İYUK 20/A` applies).
  3. **Key-Value Fact Ledger + Synced Site Map:** 2-column desktop (`1fr 340px`, stacks on mobile) pairing deterministic extracted metrics (owner, consulting firm, capacity/area, coordinates, 3 km GIS omission verdict) beside the Leaflet site map with the dashed 3 km Law 3573 ring.
  4. **Sectioned Evidence Body:** Ruled `h2` bands (`2px solid var(--ink-primary)` above headings) for Danıştay 7-ground audit findings, `[s. N]` page-cited tables, `Belge Bütünlüğü & 2009/7 Revizyon Geçmişi` (SHA-256 + `v1 → v2` diff table), and one-click copyable HKT / court questions.
- **Spacing Rhythm:** Generous separation above section headings (`32px` top / `10px` bottom) and tight internal grouping (`6px–12px`) within metadata clusters.

### Print Layout (`@media print`)
- Pure `#FFFFFF` ground, `#111315` ink, zero background tints except `1pt` borders (`border: 1pt solid #8A96A0`).
- Hide interactive shell chrome (topbar nav, theme toggle, copy buttons, interactive filter controls).
- Keep the statutory deadline notice, filing provenance metadata, SHA-256 fingerprint, `[s. N]` citations, and evidence tables intact with `break-inside: avoid` on tables and callout blocks.

---

## Elevation & Depth

**Flat by default — zero ghost cards.** Depth is communicated through **surface tone stepping** (`mineral-ground` → `sheet-white` → `recessed-surface`) and **crisp `1px` / `2px` hairline rules**, never ambient drop shadows.

- **Resting containers (ledger, map frame, dossier panels, tables):** `box-shadow: none; border: 1px solid var(--hairline);`
- **Sticky topbar & map popups only:** Minimal structural shadow (`0 1px 0 rgba(19, 27, 34, 0.08)` on sticky bars; `0 4px 12px rgba(19, 27, 34, 0.14)` on Leaflet popups).

### Named Rules
**The Flat-Sheet Rule.** Never combine a `1px` border with a soft card drop shadow. Surfaces rest flat like survey sheets on a drafting table.

---

## Shapes

Sharp, architectural cartographic geometry that mirrors legal tables and printed maps:
- **Sheets, ledger wrapper, map frame, tables:** `2px` radius (`--radius-xs`) or `0px` (`--radius-none`).
- **Buttons, inputs, selects, segmented filters, inline status tags:** `2px` to `4px` radius (`--radius-xs` / `--radius-sm`).
- **Retired:** `10px` card radii and `999px` pill buttons are removed from filters and status badges (reserved exclusively for circular map pin legend dots).
- **Browser Surfaces (themed from palette):**
  - `::selection`: `background: var(--survey-teal-tint); color: var(--ink-primary);` (dark mode: `rgba(76, 192, 212, 0.25)`).
  - `:focus-visible`: Crisp `2px solid var(--survey-teal)` with `2px` offset (never faint translucent rings).
  - Links: `text-underline-offset: 0.18em; text-decoration-thickness: 1px;`.
  - Scrollbars: Subtle thin track in `mineral-ground` with `hairline-strong` thumb.

---

## Components

### Navigation (`topbar-shell`)
Committed dark Aegean-slate band (`#14293A`, `height: 52px`) anchoring every page. Brand mark on left (`Public Sans 700`), paired with a quiet monospace scope readout (`81 İL`); flat rectangular nav links on right with a `2px` bottom indicator bar in `#4CC0D4` for the active route rather than pill fills. Theme toggle sits flush right as a crisp bordered ghost button.

### Signature Component: Statutory Clock Ledger (`docket-row`)
The core operating unit on `docs/index.html`, replacing stacked SaaS cards.
- **Structure (Desktop):** 2-zone horizontal CSS Grid (`116px 1fr`) separated by a `1px` vertical hairline, with `1px solid var(--hairline)` bottom divider between rows.
- **Zone 1 — Fixed Left Statutory Clock Column (`116px`):**
  - **Active urgent clock (`İYUK 20/A` or `Madde 14 Askı`):** Tinted `--clock-crimson-tint` cell showing large tabular countdown (`09 GÜN`), statutory label (`İYUK 20/A` or `ASKI`), and a `2px` horizontal progress bar showing days remaining vs. total window (10d or 30d).
  - **Scheduled HKT/İDK:** Tinted `--revision-ochre-tint` cell showing exact meeting date (`04 ARA`) and `HKT` / `İDK`.
  - **Open Pre-Decision (`Karar Öncesi`):** Neutral `--recessed-surface` cell with `SÜREÇ AÇIK` in `--watershed-pine`.
  - **Expired / Cancelled:** Quiet muted `--recessed-surface` cell with `SÜRE DOLDU` or `İPTAL/İADE`.
- **Zone 2 — Filing Body:**
  - **Line 1 (Provenance strip):** Monospace filing ID (`#61354`), province / district (`İZMİR · Bergama`), publication date, and sharp `2px` micro-tags (`Ek-1`, `2009/7`, `v2`, `3 km GIS`).
  - **Line 2 (Title):** Crisp `Title` weight project name linking directly to the filing digest.
  - **Line 3 (Compact signals & actions):** Consulting firm / owner + verified deterministic flags (e.g. `Zeytinlik 3573 uyarısı`, `631 m yakın dosya`) + clean inline action links (`Özet`, `Resmî PDF`, `Haritada göster`).

### Filter & Search Toolbar
Flat recessed band (`--recessed-surface` or `--sheet-white` with `1px solid var(--hairline)`) directly above the ledger. Uses joined **segmented rectangular filter buttons** (`2px` radius, `1px` shared border, `#14293A` active fill) instead of floating pill tags, paired with crisp `2px`-radius search input and province `<select>`.

### Leaflet Map & 3 km GIS Overlay
- **Map Frame:** Full-width flat container (`1px solid var(--hairline)`, `2px` radius) with a compact top control/legend strip (`--recessed-surface`, `border-bottom: 1px solid var(--hairline)`).
- **Tiles:** Muted desaturated OpenStreetMap tiles (subtle CSS filter `saturate(0.55) contrast(0.96)` in light mode; dark inverted hydrographic tone in dark mode) so vector pins and the 3 km ring read cleanly without visual noise.
- **Markers & Law 3573 Ring:** Solid high-contrast pins mapped strictly to the semantic palette (`#B91C1C` active clock, `#924D07` HKT/revision, `#0F5C6E` exact PDF coords, `#596875` province centroid). Digest site maps draw the **3 km Law 3573 reference ring** as a crisp dashed `#0F5C6E` survey boundary with distinct semantic pins for omitted olive groves (`#B91C1C`) and streams/wetlands (`#0F5C6E`).

### Buttons & Actions
- **Shape:** Sharp architectural corners (`2px` radius).
- **Primary (`button-primary`):** Survey Teal `#0F5C6E` background, `#FFFFFF` text, `600` weight; hover `#0B4452`. Used sparingly (Print PDF, Primary Filter Apply).
- **Secondary (`button-secondary`):** Sheet White `#FFFFFF`, `1px solid var(--hairline-strong)`, `#131B22` text; hover `--recessed-surface`. Used for Copy HKT Question, Download `.md`, Open Official PDF.

### Digest Integrity & Revision Panel (`Belge Bütünlüğü ve 2009/7 Geçmişi`)
Ruled technical table inside `docs/digests/<id>.html` displaying SHA-256 fingerprint (in `JetBrains Mono`), PDF size & page count, upload timestamp, and `v1 → v2` revision diff rows (page delta, consulting-firm change, coordinate shift in meters, added/removed legal terms) highlighted with `--revision-ochre-tint` only on changed cells.

---

## Do's and Don'ts

### Do:
- **Do** lead every docket row on `index.html` with the fixed-width `116px` Statutory Clock column using `JetBrains Mono` with `tabular-nums` so deadlines align vertically down the page.
- **Do** self-host `Public Sans`, `Source Serif 4`, and `JetBrains Mono` (`latin` + `latin-ext` subsets) in `docs/assets/fonts/` and verify Turkish characters (`ç ğ ı İ ö ş ü`) at every size.
- **Do** use `2px` solid section rules (`border-top: 2px solid var(--ink-primary)`) above major digest and guide sections so screen and `@media print` layouts share identical hierarchy.
- **Do** pair every semantic color state (crimson urgency, ochre revision, pine open) with explicit Turkish text labels so colorblind readers and monochrome printouts lose zero information.
- **Do** style browser surfaces (`::selection`, `:focus-visible`, `text-underline-offset`, scrollbars) from the Cadastral Hydrography palette.

### Don't:
- **Don't** use one-sided colored stripes (`border-left: 3px solid ...`) on boxes or rows — express urgency through the structured left Statutory Clock cell instead.
- **Don't** wrap every section in `10px` rounded drop-shadow cards or reintroduce Tailwind default blues (`#175cd3`) or SaaS violets (`#5925dc`).
- **Don't** use `999px` pill buttons for filter controls or metadata tags; use sharp `2px` segmented controls and inline provenance tags.
- **Don't** stack decorative uppercase kickers/eyebrows above headings, or use emoji/Unicode characters as a substitute for crisp minimal SVG icons.
- **Don't** apply monospace to body prose or headlines, and never place third-party font CDN requests in generated HTML.
