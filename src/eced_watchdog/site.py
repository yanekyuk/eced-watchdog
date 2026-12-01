"""Static HTML dashboard with Cadastral Hydrography institutional UI, interactive muted OSM/Leaflet map, statutory clock ledger, revision/2009-7 diff tracking, per-filing digests, Turkish guide, and RSS 2.0 feed."""

from __future__ import annotations

import html
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from .geo import province_centroid
from .gis import coord_cache_key, detect_spatial_omissions
from .revisions import build_revision_index, parse_pdf_url_meta

LEAFLET_CSS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
LEAFLET_JS = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
DEFAULT_SITE_URL = "https://ced.yanekyuk.com/"
LEGACY_GITHUB_HOST = "yanekyuk.github.io"
LEGACY_GITHUB_PREFIX = "/eced-watchdog"
LEGACY_WORKERS_HOST = "eced-watchdog.my-account-c56.workers.dev"

BASE_CSS = """
:root {
  color-scheme: light dark;
  --font-sans: 'Public Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-serif: 'Source Serif 4', Georgia, 'Times New Roman', serif;
  --font-mono: 'JetBrains Mono', ui-monospace, 'SFMono-Regular', Menlo, monospace;

  --shell: #14293A;
  --shell-hover: #1D384E;
  --shell-ink: #F4F7F8;
  --shell-muted: #A6BCCB;
  --shell-accent: #4CC0D4;

  --bg: #F3F5F6;
  --surface: #FFFFFF;
  --surface-subtle: #EAEFF1;
  --border: #D5DDE2;
  --border-strong: #AEB9C2;
  --text: #131B22;
  --text-secondary: #3B4954;
  --muted: #596875;

  --accent: #0F5C6E;
  --accent-deep: #0B4452;
  --accent-soft: #E8F3F5;
  --accent-border: #B3D4DC;

  --red: #B91C1C;
  --red-soft: #FDF2F2;
  --red-border: #F2B8B5;

  --amber: #924D07;
  --amber-soft: #FEF7EC;
  --amber-border: #E9C78F;

  --green: #146340;
  --green-soft: #ECF7F1;
  --green-border: #A7D9BF;

  --radius-none: 0px;
  --radius-xs: 2px;
  --radius-sm: 4px;

  accent-color: var(--accent);
  scrollbar-color: var(--border-strong) var(--bg);
}
:root:has(> head > meta[name="color-scheme"][content="light"]) {
  color-scheme: light;
}
:root:has(> head > meta[name="color-scheme"][content="dark"]) {
  color-scheme: dark;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --shell: #0A131A;
    --shell-hover: #142430;
    --shell-ink: #E6EDF2;
    --shell-muted: #8CA3B3;
    --shell-accent: #4CC0D4;

    --bg: #0E171F;
    --surface: #14212B;
    --surface-subtle: #1B2B38;
    --border: #273A4A;
    --border-strong: #3B5368;
    --text: #E6EDF2;
    --text-secondary: #B4C2CD;
    --muted: #8496A4;

    --accent: #4CC0D4;
    --accent-deep: #72D0E0;
    --accent-soft: rgba(76, 192, 212, 0.14);
    --accent-border: rgba(76, 192, 212, 0.34);

    --red: #F87171;
    --red-soft: rgba(248, 113, 113, 0.13);
    --red-border: rgba(248, 113, 113, 0.36);

    --amber: #FBBF24;
    --amber-soft: rgba(251, 191, 36, 0.12);
    --amber-border: rgba(251, 191, 36, 0.36);

    --green: #4ADE80;
    --green-soft: rgba(74, 222, 128, 0.12);
    --green-border: rgba(74, 222, 128, 0.34);
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --shell: #0A131A;
  --shell-hover: #142430;
  --shell-ink: #E6EDF2;
  --shell-muted: #8CA3B3;
  --shell-accent: #4CC0D4;

  --bg: #0E171F;
  --surface: #14212B;
  --surface-subtle: #1B2B38;
  --border: #273A4A;
  --border-strong: #3B5368;
  --text: #E6EDF2;
  --text-secondary: #B4C2CD;
  --muted: #8496A4;

  --accent: #4CC0D4;
  --accent-deep: #72D0E0;
  --accent-soft: rgba(76, 192, 212, 0.14);
  --accent-border: rgba(76, 192, 212, 0.34);

  --red: #F87171;
  --red-soft: rgba(248, 113, 113, 0.13);
  --red-border: rgba(248, 113, 113, 0.36);

  --amber: #FBBF24;
  --amber-soft: rgba(251, 191, 36, 0.12);
  --amber-border: rgba(251, 191, 36, 0.36);

  --green: #4ADE80;
  --green-soft: rgba(74, 222, 128, 0.12);
  --green-border: rgba(74, 222, 128, 0.34);
}
:root[data-theme="light"] {
  color-scheme: light;
}

*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after {
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
  }
}
body {
  margin: 0;
  font-family: var(--font-sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.58;
  font-size: 0.9375rem;
  overflow-wrap: break-word;
  -webkit-font-smoothing: antialiased;
}
::selection {
  background: var(--accent-soft);
  color: var(--text);
}
a {
  color: var(--accent);
  text-decoration: none;
  text-underline-offset: 0.18em;
  text-decoration-thickness: 1px;
  touch-action: manipulation;
}
a:hover { text-decoration: underline; color: var(--accent-deep); }
button, input, select { font-family: inherit; touch-action: manipulation; }

:where(a, button, input, select, summary, [tabindex]):focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

/* Visually hidden & accessible skip link */
.visually-hidden:where(:not(:focus-within, :active)) {
  position: absolute !important;
  clip-path: inset(50%) !important;
  overflow: hidden !important;
  width: 1px !important;
  height: 1px !important;
  margin: -1px !important;
  padding: 0 !important;
  border: 0 !important;
  white-space: nowrap !important;
}
.skip-link:focus-visible {
  position: fixed;
  top: 8px;
  left: 12px;
  z-index: 2000;
  padding: 8px 14px;
  background: var(--shell);
  color: var(--shell-ink);
  border: 2px solid var(--shell-accent);
  border-radius: var(--radius-xs);
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
}

/* Committed Aegean-Slate Shell Topbar */
.topbar {
  position: sticky;
  top: 0;
  z-index: 900;
  background: var(--shell);
  color: var(--shell-ink);
  border-bottom: 1px solid rgba(255, 255, 255, 0.12);
  box-shadow: 0 1px 0 rgba(19, 27, 34, 0.12);
}
.topbar :where(a, button):focus-visible {
  outline: 2px solid var(--shell-accent);
  outline-offset: 2px;
}
.topbar-inner {
  max-width: 1200px;
  min-block-size: 52px;
  margin: 0 auto;
  padding: 6px 20px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
}
.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: var(--shell-ink);
  font-weight: 700;
  font-size: 0.97rem;
  letter-spacing: -0.015em;
  text-decoration: none;
}
.brand:hover { text-decoration: none; color: #ffffff; }
.brand-scope {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--shell-accent);
  border: 1px solid rgba(76, 192, 212, 0.42);
  padding: 1px 6px;
  border-radius: var(--radius-xs);
  letter-spacing: 0.02em;
}
.nav-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px;
}
.nav-link {
  display: inline-flex;
  align-items: center;
  min-block-size: 36px;
  padding: 6px 11px;
  border-radius: var(--radius-xs);
  border-bottom: 2px solid transparent;
  font-size: 0.84rem;
  font-weight: 500;
  color: var(--shell-muted);
  transition: color 0.12s, background-color 0.12s;
}
.nav-link:hover {
  background: var(--shell-hover);
  color: var(--shell-ink);
  text-decoration: none;
}
.nav-link.active {
  color: var(--shell-ink);
  font-weight: 600;
  border-bottom-color: var(--shell-accent);
}
.theme-btn {
  margin-left: 8px;
  min-block-size: 32px;
  padding: 5px 10px;
  border-radius: var(--radius-xs);
  border: 1px solid rgba(255, 255, 255, 0.24);
  background: transparent;
  color: var(--shell-muted);
  cursor: pointer;
  font-size: 0.78rem;
  font-weight: 500;
  transition: color 0.12s, border-color 0.12s, background-color 0.12s;
}
.theme-btn:hover {
  border-color: var(--shell-accent);
  color: var(--shell-ink);
  background: var(--shell-hover);
}

/* Page Containers & Headings */
.wrap { max-width: 1200px; margin: 0 auto; padding: 20px 20px 68px; }
.wrap.narrow { max-width: 920px; }
h1 {
  margin: 0 0 6px;
  font-size: clamp(1.32rem, 1.15rem + 0.65vw, 1.56rem);
  font-weight: 700;
  line-height: 1.22;
  letter-spacing: -0.02em;
  text-wrap: balance;
}
h2 {
  margin: 32px 0 10px;
  padding-top: 12px;
  border-top: 2px solid var(--text);
  font-size: 1.125rem;
  font-weight: 700;
  line-height: 1.28;
  letter-spacing: -0.015em;
  text-wrap: balance;
  scroll-margin-top: 68px;
}
h3 {
  margin: 20px 0 8px;
  font-size: 0.96rem;
  font-weight: 700;
  line-height: 1.35;
  scroll-margin-top: 68px;
}
.sub { color: var(--muted); font-size: 0.89rem; margin: 0; }
.prose p, .guide-prose > p, .guide-prose li {
  font-family: var(--font-serif);
  font-size: 1.01rem;
  line-height: 1.68;
  max-width: 68ch;
  text-wrap: pretty;
}
.guide-prose > p { margin: 0 0 12px; }
.guide-prose ul { margin: 8px 0 16px; padding-left: 22px; }
.guide-prose li { margin-bottom: 7px; }

/* Masthead */
.masthead {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 10px 20px;
  margin-bottom: 14px;
}
.masthead-left { max-width: 760px; }
.masthead-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  font-size: 0.8125rem;
  color: var(--muted);
}

/* Flat Ruled Telemetry Strip */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  margin-bottom: 14px;
  background: var(--surface);
  border-top: 2px solid var(--text);
  border-right: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
  border-left: 1px solid var(--border);
}
.kpi-cell {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: center;
  gap: 5px;
  padding: 9px 10px;
  border-right: 1px solid var(--border);
  font-size: 0.8rem;
  color: var(--muted);
  text-align: center;
}
.kpi-cell:last-child { border-right: none; }
.kpi-cell strong {
  font-family: var(--font-mono);
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}
.kpi-cell.urgent strong { color: var(--red); }
.kpi-cell.accent strong { color: var(--accent); }
.kpi-cell.rev strong { color: var(--amber); }

/* Flat Map Frame */
.map-box {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
  overflow: hidden;
  margin-bottom: 14px;
}
.map-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 14px;
  padding: 8px 14px;
  background: var(--surface-subtle);
  border-bottom: 1px solid var(--border);
  font-size: 0.8rem;
  color: var(--text-secondary);
}
.map-box.collapsed .map-bar { border-bottom: none; }
.map-box.collapsed #map { display: none; }
.map-legend-inline { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; }
#map { width: 100%; height: 300px; background: var(--surface-subtle); }
#digest-map { width: 100%; height: 300px; background: var(--surface-subtle); }
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 5px; vertical-align: middle; }

/* Filter & Search Toolbar */
.controls-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
  padding: 11px 14px;
  margin-bottom: 12px;
}
.controls-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}
.controls-row + .controls-row {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}
.advanced-row { display: none; }
.advanced-row.open { display: flex; }
input[type="search"], select.filter-select {
  min-block-size: 36px;
  padding: 6px 10px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-strong);
  background-color: var(--surface);
  color: var(--text);
  font-size: 0.875rem;
}
input[type="search"]::placeholder { color: var(--muted); }
input[type="search"]:focus-visible, select.filter-select:focus-visible {
  border-color: var(--accent);
}
input[type="search"] { flex: 1 1 250px; min-width: 0; }
select.filter-select { min-width: 160px; }

/* Segmented Rectangular Filter Controls */
.seg-group {
  display: inline-flex;
  flex-wrap: wrap;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xs);
  overflow: hidden;
  background: var(--surface-subtle);
}
button.seg-btn {
  min-block-size: 32px;
  padding: 5px 11px;
  border: none;
  border-right: 1px solid var(--border);
  background: transparent;
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 0.8rem;
  font-weight: 600;
  transition: background-color 0.12s, color 0.12s;
}
button.seg-btn:last-child { border-right: none; }
button.seg-btn:hover { background: var(--surface); color: var(--text); }
button.seg-btn.active {
  background: var(--shell);
  color: var(--shell-ink);
}
button.seg-btn.rev-seg.active {
  background: var(--amber);
  color: #ffffff;
}
.ctrl-right { margin-left: auto; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
button.ghost-btn {
  min-block-size: 32px;
  padding: 5px 10px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text-secondary);
  cursor: pointer;
  font-size: 0.79rem;
  font-weight: 600;
  transition: border-color 0.12s, color 0.12s, background-color 0.12s;
}
button.ghost-btn:hover {
  color: var(--text);
  border-color: var(--accent);
  background: var(--surface-subtle);
}

/* High-Density Statutory Clock Ledger */
.list-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 0.8125rem;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.docket-ledger {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
}
.docket-row {
  display: grid;
  grid-template-columns: 124px minmax(0, 1fr);
  border-bottom: 1px solid var(--border);
  transition: background-color 0.12s;
}
.docket-row:last-child { border-bottom: none; }
.docket-row:hover { background: var(--bg); }
.docket-row.row-highlight {
  background: var(--accent-soft);
}

/* Left Statutory Countdown Column */
.clock-cell {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 3px;
  padding: 12px 12px;
  border-right: 1px solid var(--border);
  background: var(--surface-subtle);
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}
.clock-cell.urgent {
  background: var(--red-soft);
  color: var(--red);
}
.clock-cell.warn {
  background: var(--amber-soft);
  color: var(--amber);
}
.clock-cell.active-ok {
  background: var(--green-soft);
  color: var(--green);
}
.clock-cell.open-proc {
  background: var(--accent-soft);
  color: var(--accent);
}
.clock-cell.expired {
  background: var(--surface-subtle);
  color: var(--muted);
}
.clock-num {
  font-size: 0.96rem;
  font-weight: 700;
  line-height: 1.15;
  letter-spacing: -0.02em;
}
.clock-code {
  font-family: var(--font-sans);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  line-height: 1.25;
}
.clock-date {
  font-size: 0.72rem;
  opacity: 0.85;
  line-height: 1.2;
}
.clock-bar {
  margin-top: 4px;
  width: 100%;
  height: 3px;
  background: rgba(19, 27, 34, 0.12);
  overflow: hidden;
}
:root[data-theme="dark"] .clock-bar { background: rgba(230, 237, 242, 0.14); }
.clock-bar-fill {
  height: 100%;
  background: currentColor;
}

/* Right Filing Body Column */
.row-body {
  padding: 11px 16px;
  min-width: 0;
}
.card-ctx {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 4px 12px;
  font-size: 0.78rem;
  color: var(--muted);
  margin-bottom: 4px;
}
.ctx-left { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; min-width: 0; }
.ctx-loc { color: var(--text); font-weight: 600; }
.ctx-ek1 {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--accent);
}
.ctx-geo { color: var(--green); font-weight: 600; }
.ctx-sep { color: var(--border-strong); user-select: none; }
.ctx-right {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.title {
  font-weight: 600;
  font-size: 0.97rem;
  line-height: 1.36;
  letter-spacing: -0.005em;
  color: var(--text);
  margin: 0;
}
.title a { color: var(--text); }
.title a:hover { color: var(--accent); text-decoration: underline; }
.owner-line { font-size: 0.8125rem; color: var(--muted); margin: 2px 0 0; }

/* Sharp Structural Signal Tags */
.badges { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 7px; }
.badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: var(--radius-xs);
  font-size: 0.73rem;
  font-weight: 600;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  color: var(--text-secondary);
}
.badge.urgent { background: var(--red-soft); border-color: var(--red-border); color: var(--red); }
.badge.warn { background: var(--amber-soft); border-color: var(--amber-border); color: var(--amber); }
.badge.ok { background: var(--green-soft); border-color: var(--green-border); color: var(--green); }
.badge.info { background: var(--accent-soft); border-color: var(--accent-border); color: var(--accent); }
.badge.rev { background: var(--amber-soft); border-color: var(--amber-border); color: var(--amber); }
.badge.muted { color: var(--muted); font-weight: 500; }

.summary-clamp {
  margin: 7px 0 0;
  font-size: 0.855rem;
  color: var(--text-secondary);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.summary-clamp.muted { color: var(--muted); }

.rev-inline {
  margin-top: 7px;
  padding: 5px 9px;
  border-radius: var(--radius-xs);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  font-size: 0.79rem;
  color: var(--text-secondary);
}
.rev-inline strong { color: var(--amber); }

/* Quiet Inline Action Row */
.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 14px;
  font-size: 0.8rem;
  margin-top: 8px;
  padding-top: 7px;
  border-top: 1px solid var(--border);
}
.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-block-size: 30px;
  padding: 4px 11px;
  border-radius: var(--radius-xs);
  background: var(--accent);
  color: #ffffff;
  font-weight: 600;
  font-size: 0.79rem;
  border: 1px solid var(--accent);
  transition: background-color 0.12s, border-color 0.12s;
}
:root[data-theme="dark"] .btn-primary { color: #0A131A; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .btn-primary { color: #0A131A; }
}
.btn-primary:hover {
  text-decoration: none;
  background: var(--accent-deep);
  border-color: var(--accent-deep);
  color: #ffffff;
}
:root[data-theme="dark"] .btn-primary:hover { color: #0A131A; }
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .btn-primary:hover { color: #0A131A; }
}
.btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-block-size: 30px;
  padding: 4px 10px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
  font-size: 0.79rem;
  cursor: pointer;
  transition: border-color 0.12s, background-color 0.12s;
}
.btn-secondary:hover {
  text-decoration: none;
  border-color: var(--accent);
  background: var(--surface-subtle);
  color: var(--text);
}
.quiet-link {
  color: var(--muted);
  font-weight: 500;
  background: none;
  border: none;
  padding: 2px 0;
  cursor: pointer;
  font-size: 0.8rem;
}
.quiet-link:hover { color: var(--accent); text-decoration: underline; }

/* Pagination Bar */
.pager {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 16px;
}
.pager button {
  min-block-size: 36px;
  padding: 7px 16px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  font-size: 0.84rem;
  font-weight: 600;
  cursor: pointer;
}
.pager button:hover { border-color: var(--accent); color: var(--accent); }
.pager .pager-all {
  border-color: transparent;
  background: transparent;
  color: var(--muted);
  font-weight: 500;
}

/* Digest & Guide Flat Panels, Tables, Accordions */
.sheet {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
  padding: 14px 16px;
  margin: 10px 0;
}
.sheet.summary-sheet p:first-child {
  font-family: var(--font-serif);
  font-size: 1rem;
  line-height: 1.66;
  max-width: 68ch;
  text-wrap: pretty;
}
.integrity-strip {
  padding: 9px 14px;
  margin: 14px 0;
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
  font-size: 0.82rem;
  color: var(--text-secondary);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
}
table.kv {
  width: 100%;
  border-collapse: collapse;
  margin: 12px 0;
  font-size: 0.875rem;
  background: var(--surface);
  border: 1px solid var(--border);
}
table.kv th, table.kv td {
  border-bottom: 1px solid var(--border);
  padding: 9px 13px;
  text-align: left;
  vertical-align: top;
}
table.kv tr:last-child th, table.kv tr:last-child td { border-bottom: none; }
table.kv th {
  width: 240px;
  background: var(--surface-subtle);
  color: var(--text);
  font-weight: 600;
  text-wrap: balance;
}
table.data-tbl {
  width: 100%;
  border-collapse: collapse;
  margin: 10px 0;
  font-size: 0.84rem;
  background: var(--surface);
  border: 1px solid var(--border);
  font-variant-numeric: tabular-nums;
}
table.data-tbl th, table.data-tbl td {
  border-bottom: 1px solid var(--border);
  padding: 8px 10px;
  text-align: left;
  vertical-align: top;
}
table.data-tbl th {
  background: var(--surface-subtle);
  font-weight: 700;
  color: var(--text-secondary);
  font-size: 0.74rem;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  text-wrap: balance;
}
table.data-tbl tr:last-child td { border-bottom: none; }
code {
  background: var(--surface-subtle);
  border: 1px solid var(--border);
  padding: 1px 5px;
  border-radius: var(--radius-xs);
  font-size: 0.84em;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.pno {
  font-family: var(--font-mono);
  font-size: 0.82em;
  font-weight: 600;
  color: var(--accent);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
blockquote {
  margin: 10px 0;
  padding: 12px 16px;
  border: 1px solid var(--border);
  background: var(--surface-subtle);
  border-radius: var(--radius-xs);
  font-size: 0.89rem;
  color: var(--text-secondary);
}
.callout {
  padding: 13px 16px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border);
  background: var(--surface);
  margin: 12px 0;
}
.callout.rev { background: var(--amber-soft); border-color: var(--amber-border); }
.callout.urgent { background: var(--red-soft); border-color: var(--red-border); }
details.accordion {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-xs);
  margin: 8px 0;
  overflow: hidden;
}
details.accordion summary {
  padding: 11px 15px;
  cursor: pointer;
  font-weight: 600;
  font-size: 0.91rem;
  color: var(--text);
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--surface);
}
details.accordion summary::-webkit-details-marker { display: none; }
details.accordion summary::after {
  content: "+";
  font-family: var(--font-mono);
  font-size: 1rem;
  color: var(--muted);
  font-weight: 600;
}
details.accordion[open] summary::after { content: "−"; }
details.accordion[open] summary {
  border-bottom: 1px solid var(--border);
  background: var(--surface-subtle);
}
.accordion-body { padding: 14px 16px; }
.timeline {
  list-style: none;
  margin: 10px 0 0;
  padding: 0 0 0 18px;
  border-left: 2px solid var(--border-strong);
}
.timeline li { position: relative; margin: 0 0 9px; padding-left: 8px; font-size: 0.86rem; }
.timeline li::before {
  content: "";
  position: absolute;
  left: -24px;
  top: 6px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--accent);
  border: 2px solid var(--surface);
}
.hit { margin: 8px 0; font-size: 0.87rem; line-height: 1.55; }
.notice {
  margin-top: 32px;
  padding: 13px 16px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-xs);
  background: var(--surface-subtle);
  font-size: 0.82rem;
  color: var(--text-secondary);
}
.guide-toc {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 14px 0 22px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
}
.guide-toc a {
  padding: 5px 10px;
  border-radius: var(--radius-xs);
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text-secondary);
  font-size: 0.81rem;
  font-weight: 600;
}
.guide-toc a:hover { border-color: var(--accent); color: var(--accent); text-decoration: none; }
.section-head-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

/* Leaflet Map Presentation */
.leaflet-popup-content {
  color: var(--text);
  font-family: var(--font-sans);
  font-size: 0.83rem;
  line-height: 1.45;
}
.leaflet-popup-content a { color: var(--accent); }
.leaflet-popup-content-wrapper,
.leaflet-popup-tip {
  background: var(--surface);
  color: var(--text);
  border: 1px solid var(--border-strong);
}
.leaflet-popup-content-wrapper {
  border-radius: 2px;
  box-shadow: 0 4px 12px rgba(19, 27, 34, 0.22);
}
.leaflet-container a.leaflet-popup-close-button { color: var(--muted); }
.leaflet-container a.leaflet-popup-close-button:hover { color: var(--text); }
.leaflet-bar {
  border: 1px solid var(--border-strong) !important;
  border-radius: 2px !important;
  box-shadow: none !important;
}
.leaflet-bar a,
.leaflet-bar a:hover {
  background-color: var(--surface);
  color: var(--text);
  border-bottom-color: var(--border);
}
.leaflet-bar a:hover { background-color: var(--surface-subtle); }
.leaflet-control-attribution {
  background: var(--surface) !important;
  color: var(--muted) !important;
}
.leaflet-control-attribution a { color: var(--accent) !important; }
.leaflet-tile-pane {
  filter: saturate(0.42) contrast(0.96) brightness(1.02);
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) .leaflet-tile-pane {
    filter: invert(1) hue-rotate(180deg) saturate(0.36) brightness(0.86) contrast(0.95);
  }
}
:root[data-theme="dark"] .leaflet-tile-pane {
  filter: invert(1) hue-rotate(180deg) saturate(0.36) brightness(0.86) contrast(0.95);
}

/* Responsive Field Breakpoint */
@media (max-width: 960px) {
  .kpi-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .kpi-cell { border-bottom: 1px solid var(--border); }
  .kpi-cell:nth-child(3n) { border-right: none; }
  .kpi-cell:nth-last-child(-n+3) { border-bottom: none; }
}
@media (max-width: 720px) {
  .topbar-inner { padding: 6px 14px; }
  .wrap { padding: 14px 14px 54px; }
  .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .kpi-cell { justify-content: flex-start; text-align: left; border-right: 1px solid var(--border); border-bottom: 1px solid var(--border); }
  .kpi-cell:nth-child(3n) { border-right: 1px solid var(--border); }
  .kpi-cell:nth-child(2n) { border-right: none; }
  .kpi-cell:nth-last-child(-n+2) { border-bottom: none; }
  .docket-row { grid-template-columns: 1fr; }
  .clock-cell {
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px 12px;
    border-right: none;
    border-bottom: 1px solid var(--border);
    padding: 8px 12px;
  }
  .clock-bar { display: none; }
  .row-body { padding: 10px 12px; }
  table.kv th { width: 132px; }
  #map { height: 240px; }
}
@media (pointer: coarse) {
  .nav-link, button.seg-btn, button.ghost-btn, .btn-primary, .btn-secondary {
    min-block-size: 40px;
  }
}

/* Courtroom-Ready Print Stylesheet */
@media print {
  .topbar, .no-print, #digest-map, .map-box, .skip-link { display: none !important; }
  :root, :root[data-theme="dark"] {
    color-scheme: light;
    --bg: #ffffff;
    --surface: #ffffff;
    --surface-subtle: #f5f6f7;
    --border: #9aa3ab;
    --border-strong: #6b757d;
    --text: #111315;
    --text-secondary: #222629;
    --muted: #4b5563;
    --accent: #111315;
    --red: #111315;
    --amber: #111315;
    --green: #111315;
    --red-soft: #ffffff;
    --amber-soft: #ffffff;
    --green-soft: #ffffff;
    --accent-soft: #ffffff;
  }
  body { background: #ffffff; color: #111315; font-size: 10.5pt; line-height: 1.5; }
  .wrap { max-width: none; padding: 0; }
  h2 { border-top: 1.5pt solid #111315; page-break-after: avoid; }
  .sheet, .callout, table.kv, table.data-tbl, details.accordion, .notice, .integrity-strip {
    box-shadow: none;
    break-inside: avoid;
    border: 1pt solid #8a96a0;
  }
  a { color: #111315; text-decoration: underline; }
}
"""

THEME_JS = """
(() => {
  const root = document.documentElement;
  const meta = document.querySelector('meta[name="color-scheme"]');
  const mql = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  function systemScheme() {
    return mql && mql.matches ? 'dark' : 'light';
  }
  function getStored() {
    try {
      const v = localStorage.getItem('eced_theme');
      return v === 'light' || v === 'dark' ? v : null;
    } catch {
      return null;
    }
  }
  function applyScheme(stored) {
    if (stored === 'light' || stored === 'dark') {
      root.setAttribute('data-theme', stored);
      if (meta) meta.setAttribute('content', stored);
    } else {
      root.removeAttribute('data-theme');
      if (meta) meta.setAttribute('content', 'light dark');
    }
  }
  function isDarkNow() {
    const s = getStored();
    return (s || systemScheme()) === 'dark';
  }

  applyScheme(getStored());
  window.__ecedIsDark = isDarkNow;

  const btn = document.getElementById('theme-toggle');
  if (!btn) return;
  function syncLabel() {
    const dark = isDarkNow();
    btn.textContent = dark ? 'Açık Tema' : 'Koyu Tema';
    btn.setAttribute('aria-label', dark ? 'Açık temaya geç' : 'Koyu temaya geç');
  }
  syncLabel();

  btn.addEventListener('click', () => {
    const target = isDarkNow() ? 'light' : 'dark';
    const nextStored = target === systemScheme() ? null : target;
    try {
      if (nextStored) localStorage.setItem('eced_theme', nextStored);
      else localStorage.removeItem('eced_theme');
    } catch {}
    applyScheme(nextStored);
    syncLabel();
    window.dispatchEvent(new CustomEvent('eced-theme-change', { detail: { dark: target === 'dark' } }));
  });

  if (mql && mql.addEventListener) {
    mql.addEventListener('change', syncLabel);
  }
  window.addEventListener('storage', (ev) => {
    if (ev.key === 'eced_theme') {
      applyScheme(getStored());
      syncLabel();
    }
  });
})();
"""

CARTO_TILE_HELPER_JS = """
function createOsmTileLayer() {
  return L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap katkıda bulunanları'
  });
}
"""

ANALYTICS_JS = """
(() => {
  const host = window.location.hostname || '';
  const isAutomated = Boolean(navigator.webdriver)
    || document.visibilityState === 'prerender';
  const enabled = !isAutomated
    && window.location.protocol !== 'file:'
    && host !== ''
    && host !== 'localhost'
    && host !== '127.0.0.1'
    && !host.endsWith('.github.io')
    && !host.endsWith('.workers.dev');

  function refHost() {
    try {
      if (!document.referrer) return 'direct';
      const u = new URL(document.referrer);
      return u.hostname && u.hostname !== host ? u.hostname : 'direct';
    } catch {
      return 'direct';
    }
  }

  const initialRef = refHost();

  window.__ecedTrack = function(event, props) {
    if (!enabled || !event) return;
    try {
      const p = props || {};
      const body = JSON.stringify({
        event: String(event),
        page: p.page || '',
        filing_id: p.filing_id || '',
        province: p.province || '',
        stage: p.stage || '',
        detail: p.detail || '',
        ref_host: p.ref_host || initialRef,
        value: typeof p.value === 'number' ? p.value : 0
      });
      if (navigator.sendBeacon) {
        navigator.sendBeacon('/api/event', new Blob([body], { type: 'text/plain' }));
      } else {
        fetch('/api/event', { method: 'POST', body, keepalive: true, headers: { 'Content-Type': 'text/plain' } }).catch(() => {});
      }
    } catch {}
  };

  document.addEventListener('click', (ev) => {
    const el = ev.target && ev.target.closest ? ev.target.closest('[data-track-event]') : null;
    if (!el) return;
    window.__ecedTrack(el.dataset.trackEvent, {
      page: el.dataset.trackPage || document.body.dataset.page || '',
      filing_id: el.dataset.trackFid || '',
      province: el.dataset.trackProv || '',
      stage: el.dataset.trackStage || '',
      detail: el.dataset.trackDetail || ''
    });
  });
})();
"""

TR_SIGNAL_LABELS = {
    "coordinates_and_footprint": "Koordinatlar, Parsel ve Alan Büyüklüğü",
    "water_and_discharge": "Su Kullanımı, Hidrojeoloji ve Deşarj",
    "protected_land_and_olive": "Korunan Alanlar, Orman ve Zeytinlikler",
    "ecology_and_baseline": "Flora, Fauna ve Saha Metodolojisi",
    "pollutants_and_hazards": "Emisyonlar, Jeokimya ve Atıklar",
    "cost_and_capacity": "Proje Bedeli, Güç ve Kapasite",
    "splitting_and_thresholds": "Proje Parçalama, Kapasite Artışı ve Eşik Değerler",
    "agency_opinions": "Kurum Görüşleri (DSİ, İl Tarım, OGM, MAPEG, SİT)",
}

TR_DANISTAY_CATEGORIES = {
    "zeytinlik_3573": "3573 Zeytincilik (3 km)",
    "proje_parcalama": "Proje Parçalama / Eşik Değer",
    "kumulatif_etki": "Kümülatif Etki",
    "flora_fauna_mevsimsel": "Flora / Fauna & Mevsimsellik",
    "su_hidrojeoloji": "Su / Hidrojeoloji",
    "tarim_orman_korunan_alan": "5403 / Orman / Korunan Alan",
    "izleme_olcum_celiskisi": "Ölçüm / İç Tutarlılık",
}

TR_BASELINE_STATUS = {
    "field_survey_documented": "Belgelenmiş saha çalışması mevcut",
    "literature_only": "Yalnızca literatür taramasına dayalı",
    "mixed_or_unclear": "Karışık veya yöntemi belirsiz",
    "not_found": "İncelenen sayfalarda tespit edilemedi",
    "completed_pre_project": "Başvuru öncesinde tamamlanmış",
    "promised_post_approval_only": "Yalnızca onay sonrasına ertelenmiş",
    "unclear": "Belirsiz",
    "quantitatively_assessed": "Nicel değerlendirme yapılmış",
    "superficial_or_boilerplate": "Yüzeysel veya şablon düzeyinde",
    "omitted_or_not_found": "Eksik veya tespit edilemedi",
}

TR_SEVERITY = {
    "high": "YÜKSEK",
    "medium": "ORTA",
    "low": "DÜŞÜK",
}


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def _canonical_head_html(site_url: str, rel_path: str = "") -> str:
    base = (site_url or DEFAULT_SITE_URL).rstrip("/")
    rel = rel_path.lstrip("/")
    canonical = f"{base}/{rel}" if rel else f"{base}/"
    parts = [f'  <link rel="canonical" href="{_esc(canonical)}" />']
    if base.startswith("http") and LEGACY_GITHUB_HOST not in base:
        target_js = json.dumps(base)
        gh_js = json.dumps(LEGACY_GITHUB_HOST)
        wk_js = json.dumps(LEGACY_WORKERS_HOST)
        prefix_re = LEGACY_GITHUB_PREFIX.replace("/", r"\/")
        if LEGACY_WORKERS_HOST in base:
            cond = f"location.hostname==={gh_js}"
            path_expr = f"location.pathname.replace(/^{prefix_re}/,'')||'/'"
        else:
            cond = f"location.hostname==={gh_js}||location.hostname==={wk_js}"
            path_expr = f"(location.hostname==={gh_js}?location.pathname.replace(/^{prefix_re}/,''):location.pathname)||'/'"
        parts.append(
            f"  <script>if({cond}){{"
            f"var p={path_expr};"
            f"location.replace({target_js}+p+location.search+location.hash);}}</script>"
        )
    return "\n".join(parts)


def _head_assets_html(prefix: str = "") -> str:
    return (
        '  <meta name="color-scheme" content="light dark" />\n'
        '  <meta name="theme-color" content="#14293A" />\n'
        '  <script>(function(){try{var s=localStorage.getItem("eced_theme");'
        'if(s==="light"||s==="dark"){document.documentElement.setAttribute("data-theme",s);'
        'var m=document.querySelector(\'meta[name="color-scheme"]\');if(m)m.content=s;}}catch(e){}})();</script>\n'
        f'  <link rel="preload" href="{prefix}assets/fonts/public-sans-400-700-normal-latin-ext.woff2" as="font" type="font/woff2" crossorigin />\n'
        f'  <link rel="preload" href="{prefix}assets/fonts/public-sans-400-700-normal-latin.woff2" as="font" type="font/woff2" crossorigin />\n'
        f'  <link rel="stylesheet" href="{prefix}assets/fonts/fonts.css" />'
    )


def _topbar_html(active: str, prefix: str = "") -> str:
    return f"""<a class="skip-link visually-hidden" href="#main-content">İçeriğe geç</a>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{prefix}index.html">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="square" aria-hidden="true"><rect x="3" y="3" width="18" height="18"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="12" y1="3" x2="12" y2="21"/><circle cx="12" cy="12" r="2.2" fill="#4CC0D4" stroke="none"/></svg>
      <span>Türkiye e-ÇED İzleme</span>
      <span class="brand-scope" translate="no">81 İL</span>
    </a>
    <nav class="nav-links" aria-label="Ana">
      <a class="nav-link {'active' if active == 'index' else ''}" {'aria-current="page"' if active == 'index' else ''} href="{prefix}index.html">Duyurular</a>
      <a class="nav-link {'active' if active == 'guide' else ''}" {'aria-current="page"' if active == 'guide' else ''} href="{prefix}rehber.html" data-track-event="guide_opened" data-track-detail="topbar">Kullanım Rehberi</a>
      <a class="nav-link" href="{prefix}feed.xml" data-track-event="rss_clicked" data-track-detail="topbar">RSS</a>
      <a class="nav-link" href="https://eced-duyuru.csb.gov.tr/eced-prod/duyurular.xhtml" target="_blank" rel="noopener" data-track-event="portal_clicked" data-track-detail="topbar">Resmi e-ÇED ↗</a>
      <button id="theme-toggle" class="theme-btn" type="button" aria-label="Tema değiştir">Tema</button>
    </nav>
  </div>
</header>"""


def _best_active_clock(filing: dict[str, Any]) -> dict[str, Any] | None:
    clocks = filing.get("statutory_clocks") or []
    dated = [c for c in clocks if c.get("days_remaining") is not None]
    if dated:
        dated.sort(key=lambda c: c["days_remaining"])
        return dated[0]
    return clocks[0] if clocks else None


def _stage_filter_bucket(filing: dict[str, Any]) -> str:
    dt = (filing.get("decision_type") or "").lower()
    if "iptal" in dt or "iade" in dt:
        return "iptal_iade"
    clocks = filing.get("statutory_clocks") or []
    codes = {c.get("code") for c in clocks}
    if "iyuk_20a" in codes:
        return "iyuk_20a"
    if "aski_10d" in codes:
        return "aski_10d"
    if "hkt" in codes or "idk" in codes:
        return "hkt_idk"
    if "process_open" in codes:
        return "process_open"
    return "other"


def _clock_cell_html(filing: dict[str, Any], clock: dict[str, Any] | None) -> str:
    """Render the fixed-width left statutory countdown cell for the Statutory Clock Ledger."""
    dt = (filing.get("decision_type") or "").lower()
    if "iptal" in dt or "iade" in dt:
        return (
            '<div class="clock-cell expired">'
            '<span class="clock-num">—</span>'
            '<span class="clock-code">İptal / İade</span>'
            '</div>'
        )
    if not clock:
        return (
            '<div class="clock-cell expired">'
            '<span class="clock-num">—</span>'
            '<span class="clock-code">Süre Kaydı Yok</span>'
            '</div>'
        )
    code = clock.get("code", "")
    dr = clock.get("days_remaining")
    deadline = clock.get("deadline") or ""
    if code == "process_open":
        return (
            '<div class="clock-cell open-proc">'
            '<span class="clock-num">AÇIK</span>'
            '<span class="clock-code">m. 8 / 16</span>'
            '<span class="clock-date">Karar öncesi</span>'
            '</div>'
        )
    label = {
        "iyuk_20a": "İYUK 20/A",
        "aski_10d": "Madde 14 Askı",
        "hkt": "HKT Toplantısı",
        "idk": "İDK Toplantısı",
    }.get(code, "Yasal Süre")
    total_window = 30 if code == "iyuk_20a" else (10 if code == "aski_10d" else 0)

    if dr is None:
        return (
            f'<div class="clock-cell warn">'
            f'<span class="clock-num">TARİH</span>'
            f'<span class="clock-code">{_esc(label)}</span>'
            f'<span class="clock-date">İlan metninde</span>'
            f'</div>'
        )
    if dr < 0:
        return (
            f'<div class="clock-cell expired">'
            f'<span class="clock-num">DOLDU</span>'
            f'<span class="clock-code">{_esc(label)}</span>'
            f'<span class="clock-date">{_esc(deadline)}</span>'
            f'</div>'
        )
    cls = "urgent" if dr <= 7 else ("warn" if dr <= 15 else "active-ok")
    day_txt = "SON GÜN" if dr == 0 else f"{dr:02d} GÜN"
    bar_html = ""
    if total_window > 0:
        pct = max(4, min(100, round((dr / total_window) * 100)))
        bar_html = f'<div class="clock-bar" aria-hidden="true"><div class="clock-bar-fill" style="width:{pct}%"></div></div>'
    return (
        f'<div class="clock-cell {cls}">'
        f'<span class="clock-num">{_esc(day_txt)}</span>'
        f'<span class="clock-code">{_esc(label)}</span>'
        f'<span class="clock-date">{_esc(deadline)}</span>'
        f'{bar_html}'
        f'</div>'
    )


def _clock_badge_html(clock: dict[str, Any] | None) -> str:
    if not clock:
        return ""
    dr = clock.get("days_remaining")
    code = clock.get("code", "")
    if code == "process_open":
        return '<span class="badge info">Karar Öncesi (m. 8/16)</span>'
    label = {
        "iyuk_20a": "İYUK 20/A",
        "aski_10d": "Madde 14 Askı",
        "hkt": "HKT",
        "idk": "İDK",
    }.get(code, "Yasal Süre")
    if dr is None:
        return f'<span class="badge warn">{_esc(label)} · Tarih duyuruda</span>'
    if dr < 0:
        return f'<span class="badge muted">{_esc(label)} · Süresi doldu</span>'
    if dr <= 7:
        return f'<span class="badge urgent">{_esc(label)} · {dr} gün kaldı ({clock["deadline"]})</span>'
    if dr <= 15:
        return f'<span class="badge warn">{_esc(label)} · {dr} gün kaldı ({clock["deadline"]})</span>'
    return f'<span class="badge ok">{_esc(label)} · {dr} gün kaldı ({clock["deadline"]})</span>'


def _revision_badges_html(rev_entry: dict[str, Any] | None) -> str:
    if not rev_entry:
        return ""
    flags = rev_entry.get("flags") or []
    out: list[str] = []
    if "pdf_changed" in flags:
        ver = rev_entry.get("revision_count", 2)
        out.append(f'<span class="badge urgent">PDF Revizyonu (v{ver})</span>')
    if "circular_2009_7" in flags:
        out.append('<span class="badge urgent">2009/7 Revizyon</span>')
    if "portal_text_changed" in flags:
        out.append('<span class="badge rev">Portal Kaydı Değişti</span>')
    if "multi_stage" in flags:
        n_st = len(rev_entry.get("timeline") or [])
        out.append(f'<span class="badge rev">{n_st} Aşama</span>')
    if "related_filing" in flags:
        n_rel = len(rev_entry.get("related_filings") or [])
        out.append(f'<span class="badge rev">{n_rel} İlişkili</span>')
    if "legacy_resurfaced" in flags:
        gap = rev_entry.get("legacy_gap_years") or 1
        out.append(f'<span class="badge warn">Eski Dosya ({gap}+ yıl)</span>')
    return " ".join(out)


def _marker_color(filing: dict[str, Any], has_digest: bool) -> str:
    clock = _best_active_clock(filing)
    if clock:
        code = clock.get("code", "")
        dr = clock.get("days_remaining")
        if code == "process_open":
            return "#0F5C6E"
        if dr is not None:
            if 0 <= dr <= 7:
                return "#B91C1C"
            if 8 <= dr <= 15:
                return "#924D07"
            if dr > 15:
                return "#146340"
            return "#596875"
        return "#924D07"
    if filing.get("project_type") == "Ek-1" or has_digest:
        return "#0F5C6E"
    return "#596875"


def _render_revision_section_html(
    filing_id: str,
    pdf_info: dict[str, Any],
    doc_meta: dict[str, Any],
    rev_entry: dict[str, Any] | None,
) -> str:
    rev_entry = rev_entry or {}
    rev_hist = rev_entry.get("revision_history") or []
    latest_diff = rev_entry.get("latest_pdf_diff")
    timeline = rev_entry.get("timeline") or []
    related = rev_entry.get("related_filings") or []
    portal_changes = rev_entry.get("portal_change_log") or []

    url_meta = parse_pdf_url_meta(
        pdf_info.get("source_url")
        or (doc_meta["pdf_urls"][0]["url"] if doc_meta.get("pdf_urls") else "")
    )

    has_notable = bool(latest_diff or len(timeline) >= 2 or related or portal_changes)

    # Compact single-line integrity strip when cleanly v1 with no multi-stage/related alerts
    if not has_notable:
        return (
            f'<div class="integrity-strip">'
            f'<span class="badge ok">v1 Arşivlendi</span>'
            f'<span>SHA-256: <code translate="no">{_esc((pdf_info.get("sha256") or "")[:16])}…</code></span>'
            f'<span>Yükleme: <code translate="no">{_esc(url_meta.get("upload_date") or doc_meta.get("submitted_at") or "—")}</code></span>'
            f'<span style="color:var(--muted);">Rapor değiştirilirse sürümler arası fark (v1→v2) otomatik kaydedilir.</span>'
            f'</div>'
        )

    parts: list[str] = [
        '<h2>Belge Bütünlüğü, Revizyon ve Süreç Geçmişi</h2>',
        '<p class="sub">Her PDF dosyasının SHA-256 özeti, yükleme tarihi ve teknik göstergeleri arşivlenir; 2009/7 Genelgesi kapsamındaki değişiklikler sürümler arası fark olarak kaydedilir.</p>',
    ]

    if latest_diff:
        check_rows = ""
        for ch in latest_diff.get("audit_check_changes") or []:
            badge_cls = "urgent" if ch["direction"] == "removed" else "ok"
            arrow = f"{'VAR' if ch['from'] else 'YOK'} → {'VAR' if ch['to'] else 'YOK'}"
            check_rows += (
                f'<tr><th scope="row">{_esc(ch["label"])}</th>'
                f'<td><span class="badge {badge_cls}">{_esc(arrow)}</span></td></tr>'
            )
        sig_deltas = latest_diff.get("signal_page_deltas") or {}
        if sig_deltas:
            delta_str = ", ".join(
                f"{TR_SIGNAL_LABELS.get(k, k)}: {'+' if v > 0 else ''}{v} s."
                for k, v in sig_deltas.items()
            )
            check_rows += f'<tr><th scope="row">Bölüm Sayfa Değişimleri</th><td>{_esc(delta_str)}</td></tr>'
        if latest_diff.get("coordinate_shift_m") is not None:
            check_rows += (
                f'<tr><th scope="row">Koordinat Kayması</th>'
                f'<td><span class="badge urgent">{latest_diff["coordinate_shift_m"]:.0f} metre</span></td></tr>'
            )
        parts.append(
            f'<div class="callout rev">'
            f'<strong>PDF Revizyonu Tespit Edildi (v{latest_diff["from_version"]} → v{latest_diff["to_version"]}):</strong> '
            f'{_esc(latest_diff["summary_tr"])}'
            f'{f"<table class=kv style=margin-top:10px;>{check_rows}</table>" if check_rows else ""}'
            f'</div>'
        )

    if rev_hist:
        hist_rows = []
        for snap in rev_hist:
            hist_rows.append(
                f"<tr>"
                f"<td><code translate=\"no\">v{snap.get('version', 1)}</code></td>"
                f"<td><code translate=\"no\">{_esc(snap.get('observed_at') or '—')}</code></td>"
                f"<td>{_esc(snap.get('decision_type') or '—')}</td>"
                f"<td><code translate=\"no\">{_esc(snap.get('pdf_upload_date') or snap.get('submitted_at') or '—')}</code></td>"
                f"<td>{_esc(snap.get('page_count') or '—')}</td>"
                f"<td><code translate=\"no\">{_esc((snap.get('sha256') or '')[:16])}…</code></td>"
                f"</tr>"
            )
        parts.append(
            '<table class="data-tbl">'
            '<thead><tr><th scope="col">Sürüm</th><th scope="col">Arşiv Tarihi</th><th scope="col">Aşama</th><th scope="col">Yükleme Tarihi</th><th scope="col">Sayfa</th><th scope="col">SHA-256</th></tr></thead>'
            f'<tbody>{"".join(hist_rows)}</tbody></table>'
        )

    if len(timeline) >= 2:
        tl_items = "".join(
            f'<li><strong>{_esc(t["announcement_date_tr"])}</strong> — '
            f'<span class="badge">{_esc(t["decision_type"])}</span> '
            f'<span class="sub">(yükleme: <code translate="no">{_esc(t.get("pdf_upload_date") or t.get("submitted_at") or "—")}</code>)</span></li>'
            for t in timeline
        )
        parts.append(f'<h3>Dosya #{_esc(filing_id)} Süreç Zaman Çizelgesi</h3><ul class="timeline">{tl_items}</ul>')

    if portal_changes:
        pc_rows = "".join(
            f'<tr><td><code translate="no">{_esc(c.get("detected_at"))}</code></td>'
            f'<td><code translate="no">{_esc(", ".join(c.get("changed_fields") or []))}</code></td>'
            f'<td>{_esc(c.get("prev_submitted_at") or "—")} → {_esc(c.get("new_submitted_at") or "—")}</td></tr>'
            for c in portal_changes
        )
        parts.append(
            '<h3>Portal Değişiklik Kaydı</h3>'
            '<table class="data-tbl"><thead><tr><th scope="col">Tespit</th><th scope="col">Değişen Alanlar</th><th scope="col">Yükleme Zamanı</th></tr></thead>'
            f'<tbody>{pc_rows}</tbody></table>'
        )

    if related:
        rel_rows = []
        for r in related:
            rid = r["filing_id"]
            link_cell = (
                f'<a href="{_esc(rid)}.html"><strong>#{_esc(rid)} (Ön Özet)</strong></a>'
                if r.get("has_digest")
                else f'<code translate="no">#{_esc(rid)}</code>'
            )
            rel_rows.append(
                f"<tr><td>{link_cell}</td>"
                f"<td>{_esc(r.get('announcement_date_tr') or '—')}</td>"
                f"<td><span class='badge'>{_esc(r.get('decision_type') or '—')}</span></td>"
                f"<td>{_esc(r.get('project_name') or '')}<br/><span class='sub'>{_esc(r.get('detail') or '')}</span></td></tr>"
            )
        parts.append(
            '<h3>Aynı İlçede İlişkili / Tekrar veya Parçalı Başvurular</h3>'
            '<table class="data-tbl"><thead><tr><th scope="col">Dosya</th><th scope="col">Tarih</th><th scope="col">Aşama</th><th scope="col">Proje ve Eşleşme Nedeni</th></tr></thead>'
            f'<tbody>{"".join(rel_rows)}</tbody></table>'
        )

    return "\n".join(parts)


def _render_gis_section_html(
    gis_entry: dict[str, Any] | None,
    gis_alerts: list[dict[str, Any]],
) -> str:
    if not gis_entry:
        return ""
    cats = gis_entry.get("categories") or {}
    sev_cls = {"high": "urgent", "medium": "warn", "info": "info"}
    alerts_html = ""
    if gis_alerts:
        has_high = any(a.get("severity") == "high" for a in gis_alerts)
        alert_items = "".join(
            f'<div class="hit"><span class="badge {sev_cls.get(a["severity"], "muted")}">'
            f'{_esc(TR_SEVERITY.get(a["severity"], "BİLGİ"))}</span> '
            f'<strong>{_esc(a["title"])}</strong> — {_esc(a["detail"])}</div>'
            for a in gis_alerts
        )
        alerts_html = f'<div class="callout {"urgent" if has_high else "rev"}" style="margin-top:10px;">{alert_items}</div>'

    def fmt_cat(key: str) -> str:
        c = cats.get(key) or {}
        cnt = c.get("count", 0)
        if not cnt:
            return '<span style="color:var(--muted)">3 km içinde kayıt tespit edilmedi</span>'
        d = c.get("min_distance_m")
        samples = []
        for s in (c.get("nearest") or [])[:3]:
            lbl = s.get("name") or s.get("kind") or ""
            samples.append(f"{lbl} (~{s['distance_m']} m)")
        return f"<strong>{cnt} kayıt</strong> · en yakın <code>~{d} m</code>" + (
            f" — {_esc(', '.join(samples))}" if samples else ""
        )

    return (
        '<h3>Bağımsız Mekânsal Doğrulama (3 km · OpenStreetMap)</h3>'
        f'{alerts_html}'
        '<table class="kv">'
        f'<tr><th scope="row">Zeytinlik / Meyve Bahçesi (3573 m.20)</th><td>{fmt_cat("olive_or_orchard")}</td></tr>'
        f'<tr><th scope="row">Akarsu / Sulak Alan / Su Kaynağı</th><td>{fmt_cat("water_bodies")}</td></tr>'
        f'<tr><th scope="row">Korunan Alan / Orman</th><td>{fmt_cat("protected_or_forest")}</td></tr>'
        f'<tr><th scope="row">En Yakın Yerleşimler (Yöre Sakinleri)</th><td>{fmt_cat("settlements")}</td></tr>'
        f'<tr><th scope="row">Okul / Sağlık Tesisleri</th><td>{fmt_cat("sensitive_facilities")}</td></tr>'
        '</table>'
        '<p class="sub"><em>Not:</em> OpenStreetMap gönüllü harita verisidir; haritada eksik veya eski kayıtlar olabilir. Kesin mesafe ve zeytinlik/korunan alan tespiti için uydu görüntüsü, İlçe Tarım kayıtları ve mahallinde keşif esas alınmalıdır.</p>'
    )


def render_digest_html(
    saved: dict[str, Any],
    raw_md_filename: str,
    rev_entry: dict[str, Any] | None = None,
    gis_entry: dict[str, Any] | None = None,
    site_url: str = DEFAULT_SITE_URL,
) -> str:
    filing = saved["filing"]
    docs = filing.get("documents") or [{}]
    doc_meta = docs[0]
    pdf_info = saved["pdf_info"]
    analysis = saved["analysis"]
    filing_id = doc_meta.get("filing_id") or "bilinmiyor"
    pdf_url = doc_meta["pdf_urls"][0]["url"] if doc_meta.get("pdf_urls") else ""
    stage_bucket = _stage_filter_bucket(filing)
    digest_track_json = json.dumps(
        {
            "page": "digest",
            "filing_id": str(filing_id),
            "province": filing.get("province", ""),
            "stage": stage_bucket,
        },
        ensure_ascii=False,
    )

    geo = analysis.get("geo") or {}
    if geo.get("lat") and geo.get("lon"):
        g_lat, g_lon = geo["lat"], geo["lon"]
        g_prec = geo.get("precision", "province_centroid")
        g_pts = geo.get("points") or []
    else:
        g_lat, g_lon = province_centroid(filing.get("province", ""))
        g_prec = "province_centroid"
        g_pts = []

    geo_caption = (
        f"PDF metninden çıkarılan kesin proje koordinatları ({geo.get('point_count', len(g_pts))} nokta, "
        f"datum: {geo.get('datum') or 'WGS84'}, sayfa: {', '.join(f's.{p}' for p in (geo.get('pages') or [])[:6])})."
        if g_prec == "exact_pdf"
        else "PDF dosyasında metin olarak okunabilir koordinat tablosu tespit edilemediği için il merkezi yaklaşık konum olarak gösterilmektedir."
    )
    zoom_lvl = 12 if g_prec == "exact_pdf" else 8
    osm_url = f"https://www.openstreetmap.org/?mlat={g_lat}&mlon={g_lon}#map={zoom_lvl}/{g_lat}/{g_lon}"
    gmaps_url = f"https://www.google.com/maps/search/?api=1&query={g_lat},{g_lon}"

    checks = analysis["audit_checks"]
    check_rows = [
        ("Saha veya arazi çalışması ifadesi", checks.get("mentions_field_survey", False), "required"),
        ("Literatür taraması ifadesi", checks.get("mentions_literature_only_cue", False), "info"),
        ("Mevsimsel örnekleme ifadesi", checks.get("mentions_seasonal_sampling", False), "required"),
        ("Kümülatif etki değerlendirmesi ifadesi", checks.get("mentions_cumulative_impact", False), "required"),
        ("3573 sayılı Zeytincilik Kanunu veya zeytinlik ifadesi", checks.get("mentions_olive_law_3573", False), "required"),
        ("Yeraltı suyu, akifer veya hidrojeoloji ifadesi", checks.get("mentions_groundwater_or_aquifer", False), "required"),
        ("Endemik tür, IUCN veya Bern Sözleşmesi ifadesi", checks.get("mentions_iucn_or_endemic", False), "required"),
        ("Kapasite artışı, ilave ünite veya eşik değer ifadesi", checks.get("mentions_capacity_or_splitting", False), "watch"),
        ("2009/7 Genelgesi veya yargı kararı sonrası revizyon ifadesi", checks.get("mentions_circular_2009_7_or_revision", False), "watch"),
        ("Kurum görüşleri (DSİ, İl Tarım, OGM, MAPEG)", checks.get("mentions_agency_opinions", False), "required"),
        ("Deprem, fay hattı veya jeoteknik stabilite ifadesi", checks.get("mentions_seismic_or_geotech", False), "info"),
    ]
    checks_html_parts: list[str] = []
    for lbl, ok, mode in check_rows:
        if mode == "watch":
            badge = (
                '<span class="badge warn">Metinde geçmektedir — parçalama / 2009/7 kontrolü</span>'
                if ok
                else '<span class="badge muted">Tespit edilmedi</span>'
            )
        elif mode == "info":
            badge = (
                '<span class="badge warn">Literatür ifadesi mevcut</span>'
                if ok
                else '<span class="badge muted">Tespit edilmedi</span>'
            )
        else:
            badge = (
                '<span class="badge ok">Metinde yer almaktadır</span>'
                if ok
                else '<span class="badge urgent">Tespit edilemedi — PDF kontrolü gerekir</span>'
            )
        checks_html_parts.append(f'<tr><th scope="row">{_esc(lbl)}</th><td>{badge}</td></tr>')
    checks_html = "\n".join(checks_html_parts)

    sig_blocks: list[str] = []
    for k, sig in analysis["signals"].items():
        tr_label = TR_SIGNAL_LABELS.get(k, sig["label"])
        pages_preview = ", ".join(f"s.{p}" for p in sig["pages"][:14])
        if sig["page_count"] > 14:
            pages_preview += f" (+{sig['page_count'] - 14} sayfa)"
        hits_html = "\n".join(
            f'<div class="hit"><span class="pno">[s. {h["page"]}]</span> <code>{_esc(h["match"])}</code> — {_esc(h["snippet"])}</div>'
            for h in sig["samples"][:6]
        ) or '<div class="hit" style="color:var(--muted)">Eşleşme bulunamamıştır.</div>'
        sig_blocks.append(
            f'<div style="margin-bottom:14px;"><h3 style="margin-top:4px;">{_esc(tr_label)} '
            f'<span style="color:var(--muted);font-weight:400;font-size:0.83rem">({sig["page_count"]} sayfa: {_esc(pages_preview or "yok")})</span></h3>'
            f"{hits_html}</div>"
        )

    headings_html = "\n".join(
        f'<li><span class="pno">[s. {pno}]</span> {_esc(h)}</li>'
        for pno, h in analysis.get("headings", [])[:20]
    )

    clocks_html = " ".join(_clock_badge_html(c) for c in filing.get("statutory_clocks") or [])
    rev_badges_html = _revision_badges_html(rev_entry)
    rev_section_html = _render_revision_section_html(filing_id, pdf_info, doc_meta, rev_entry)
    gis_alerts = detect_spatial_omissions(gis_entry, checks)
    gis_section_html = _render_gis_section_html(gis_entry, gis_alerts)
    gis_high_badge = (
        '<span class="badge urgent">3 km Mekânsal Uyarı</span>'
        if any(a.get("severity") == "high" for a in gis_alerts)
        else ""
    )

    llm_block = ""
    llm = saved.get("llm_synthesis")
    if llm and llm.get("result"):
        res = llm["result"]
        ba = res["baseline_assessment"]
        pages_used = ", ".join(f"s.{p}" for p in llm.get("pages_sent") or [])
        facts_html = "\n".join(
            f'<tr><th scope="row">{_esc(kf["label"])}</th><td>{_esc(kf["value"])} <span class="pno">[s. {kf["page"]}]</span></td></tr>'
            for kf in res.get("key_facts") or []
        )
        sev_cls = {"high": "urgent", "medium": "warn", "low": "muted"}
        flags_html = "\n".join(
            f'<div class="hit"><span class="badge {sev_cls.get(rf["severity"], "muted")}">{_esc(TR_SEVERITY.get(rf["severity"], rf["severity"].upper()))}</span> '
            + (
                f'<span class="badge">{_esc(TR_DANISTAY_CATEGORIES.get(rf["category"], rf["category"]))}</span> '
                if rf.get("category")
                else ""
            )
            + f'<strong>{_esc(rf["title"])}</strong> '
            f'<span class="pno">[{", ".join(f"s. {p}" for p in rf.get("pages") or [])}]</span> — {_esc(rf["detail"])}</div>'
            for rf in res.get("red_flags") or []
        )
        bilirkisi = res.get("recommended_bilirkisi_disciplines") or []
        bilirkisi_html = ""
        if bilirkisi:
            pills_b = " ".join(f'<span class="badge info">{_esc(d)}</span>' for d in bilirkisi)
            bilirkisi_html = (
                f'<h3>Keşif ve Bilirkişi Heyeti İçin Önerilen Uzmanlık Alanları</h3>'
                f'<section class="sheet"><div class="badges" style="margin-top:0;">{pills_b}</div>'
                f'<p class="sub" style="margin-top:8px;">Bilirkişi heyetinin tek sayıda uzmandan oluşması, proje niteliğine uygun tüm disiplinleri içermesi ve plan kararlarıyla ilişkili davalarda Şehir ve Bölge Plancısına yer verilmesi gerekmektedir.</p></section>'
            )
        agency_sum = (res.get("agency_opinions_summary") or "").strip()
        agency_html = (
            f'<h3>Kurum Görüşleri (DSİ / İl Tarım / OGM / MAPEG)</h3>'
            f'<section class="sheet"><p style="margin:0;font-size:0.9rem;">{_esc(agency_sum)}</p></section>'
            if agency_sum
            else ""
        )
        comp_permits = res.get("companion_permits_to_watch") or []
        comp_html = ""
        if comp_permits:
            pills_p = " ".join(f'<span class="badge rev">{_esc(p)}</span>' for p in comp_permits)
            comp_html = (
                f'<h3>Bağlantılı Diğer İdari İzin ve Plan Süreçleri</h3>'
                f'<section class="sheet"><div class="badges" style="margin-top:0;">{pills_p}</div>'
                f'<p class="sub" style="margin-top:8px;">Projenin sektörü ve kapsamı gereği ÇED sürecine paralel yürüyebilecek diğer ruhsat, lisans veya imar/plan işlemleri.</p></section>'
            )
        q_list = res.get("hkt_and_petition_questions") or []
        qs_html = "\n".join(
            f'<li>{_esc(q["question_tr"])} <span class="pno">[{", ".join(f"s. {p}" for p in q.get("pages") or [])}]</span></li>'
            for q in q_list
        )
        qs_plain = "\n".join(
            f"{i}. {q['question_tr']} [{', '.join(f's. {p}' for p in q.get('pages') or [])}]"
            for i, q in enumerate(q_list, start=1)
        )
        en_details = ""
        if res.get("executive_summary_en"):
            en_details = (
                f'<details lang="en" style="margin-top:10px;font-size:0.86rem;color:var(--muted);">'
                f'<summary style="cursor:pointer;">English summary</summary>'
                f'<p style="margin:6px 0 0;font-family:var(--font-serif);">{_esc(res["executive_summary_en"])}</p></details>'
            )
        llm_block = f"""
  <h2>Bilimsel Ön Değerlendirme <span class="badge" translate="no">{_esc(llm.get('model'))}</span></h2>
  <p class="sub">Resmi PDF'ten seçilen {len(llm.get('pages_sent') or [])} sayfa ({_esc(pages_used)}) üzerinden üretilmiştir; her bulguyu <code>[s. N]</code> kaynağından doğrulayınız.</p>
  <section class="sheet summary-sheet" style="margin-top:10px;">
    <p style="margin-top:0;"><strong>Özet:</strong> {_esc(res['executive_summary_tr'])}</p>
    {en_details}
    <div class="badges" style="margin-top:10px;">
      <span class="badge">Saha: {_esc(TR_BASELINE_STATUS.get(ba['field_survey_status'], ba['field_survey_status']))}</span>
      <span class="badge">Mevsimsellik: {_esc(TR_BASELINE_STATUS.get(ba['seasonal_sampling_status'], ba['seasonal_sampling_status']))}</span>
      <span class="badge">Kümülatif: {_esc(TR_BASELINE_STATUS.get(ba['cumulative_impact_status'], ba['cumulative_impact_status']))}</span>
    </div>
    <p class="sub" style="margin-top:10px;color:var(--text-secondary);"><strong>Zeytinlik ve Korunan Alanlar:</strong> {_esc(ba['olive_and_protected_status'])}<br/>{_esc(ba['explanation'])}</p>
  </section>
  {f'<h3>Danıştay Ölçütlerine Göre Bilimsel ve Hukuki Bulgular</h3><section class="sheet">{flags_html}</section>' if flags_html else ''}
  {f'<h3>Öne Çıkan Sayısal Bulgular</h3><table class="kv">{facts_html}</table>' if facts_html else ''}
  {agency_html}
  {comp_html}
  {bilirkisi_html}
  {f'<div class="section-head-row" style="margin-top:20px;"><h3 style="margin:0;">HKT Tutanakları ve Bilirkişi İçin Taslak Teknik Sorular</h3><div style="display:flex;align-items:center;gap:8px;"><span id="copy-qs-status" class="visually-hidden" aria-live="polite"></span><button type="button" class="btn-secondary no-print" id="copy-qs-btn">Soruları Kopyala</button></div></div><section class="sheet" style="margin-top:8px;"><ul style="margin:0;padding-left:20px;">{qs_html}</ul><textarea id="qs-plain" style="display:none;" aria-hidden="true">{_esc(qs_plain)}</textarea></section>' if qs_html else ''}
  <p class="sub" style="margin-top:10px;"><em>İnceleme sınırları:</em> {_esc(res.get('data_limitations', ''))}</p>
"""

    gis_markers: list[dict[str, Any]] = []
    if gis_entry:
        cats = gis_entry.get("categories") or {}
        cat_colors = {
            "olive_or_orchard": "#B91C1C",
            "water_bodies": "#0F5C6E",
            "protected_or_forest": "#146340",
            "settlements": "#3B4954",
            "sensitive_facilities": "#924D07",
        }
        for ck, col in cat_colors.items():
            for item in ((cats.get(ck) or {}).get("nearest") or [])[:2]:
                gis_markers.append(
                    {
                        "lat": item["lat"],
                        "lon": item["lon"],
                        "color": col,
                        "label": f"{item.get('kind', '')}: {item.get('name') or 'Adsız'} (~{item['distance_m']} m)",
                    }
                )

    map_payload = json.dumps(
        {
            "lat": g_lat,
            "lon": g_lon,
            "zoom": zoom_lvl,
            "precision": g_prec,
            "points": g_pts,
            "gis_markers": gis_markers,
            "label": f"{filing['province']} / {filing['district']} — {filing['project_name'][:90]}",
        },
        ensure_ascii=False,
    )

    return f"""<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
{_head_assets_html("../")}
{_canonical_head_html(site_url, f"digests/{filing_id}")}
  <title>e-ÇED Ön Özet #{_esc(filing_id)} — {_esc(filing['province'])} / {_esc(filing['district'])}</title>
  <link rel="stylesheet" href="{LEAFLET_CSS}" />
  <style>{BASE_CSS}</style>
</head>
<body data-page="digest">
{_topbar_html('digest', prefix='../')}
<main id="main-content" class="wrap narrow">
  <header style="margin-bottom:16px;">
    <div class="card-ctx no-print" style="margin-bottom:8px;">
      <span><a href="../index.html">← Duyurulara dön</a> · <strong>{_esc(filing['province'])} / {_esc(filing['district'])}</strong> · {_esc(filing['project_type'])} · {_esc(filing['sector'])}</span>
      <span class="ctx-right"><code translate="no">#{_esc(filing_id)}</code> · {_esc(filing['announcement_date_tr'])}</span>
    </div>
    <h1>{_esc(filing['project_name'])}</h1>
    <p class="sub">{_esc(filing['project_owner'])}</p>
    <div class="badges" style="margin-top:10px;">
      <span class="badge">{_esc(filing['decision_type'])}</span>
      {clocks_html}
      {rev_badges_html}
      {gis_high_badge}
    </div>
    <div class="actions no-print" style="border-top:none;padding-top:6px;">
      <a class="btn-primary" href="{_esc(pdf_url)}" target="_blank" rel="noopener" data-track-event="official_pdf_clicked" data-track-fid="{_esc(filing_id)}" data-track-prov="{_esc(filing['province'])}" data-track-stage="{_esc(stage_bucket)}" data-track-detail="digest">Resmi PDF Dosyası ↗</a>
      <a class="btn-secondary" href="{_esc(doc_meta.get('portal_doc_url', ''))}" target="_blank" rel="noopener" data-track-event="portal_clicked" data-track-fid="{_esc(filing_id)}" data-track-prov="{_esc(filing['province'])}" data-track-stage="{_esc(stage_bucket)}" data-track-detail="digest">e-ÇED Portal Kaydı ↗</a>
      <a class="btn-secondary" href="{_esc(raw_md_filename)}" data-track-event="markdown_downloaded" data-track-fid="{_esc(filing_id)}" data-track-prov="{_esc(filing['province'])}" data-track-stage="{_esc(stage_bucket)}" data-track-detail="digest">Markdown (.md)</a>
      <button type="button" class="btn-secondary" onclick="window.print()">Yazdır / PDF</button>
    </div>
  </header>

  <table class="kv">
    <tr><th scope="row">Hazırlayan Kuruluş</th><td>{_esc(doc_meta.get('consulting_firm') or '—')}</td></tr>
    <tr><th scope="row">Sektör / Alt Sektör</th><td>{_esc(filing['sector'])} / {_esc(filing['sub_sector'])}</td></tr>
    <tr><th scope="row">Duyuru ve Yükleme</th><td>Duyuru: <code translate="no">{_esc(filing['announcement_date_tr'])}</code> · Yükleme: <code translate="no">{_esc(doc_meta.get('submitted_at') or '—')}</code></td></tr>
    <tr><th scope="row">PDF Kapsamı</th><td>{pdf_info['bytes'] / 1024 / 1024:.2f}&nbsp;MB · {analysis['page_count']} sayfa ({analysis['text_pages']} metin / {analysis['scanned_or_blank_pages']} taranmış) · <a href="{_esc(osm_url)}" target="_blank" rel="noopener">OpenStreetMap ↗</a> · <a href="{_esc(gmaps_url)}" target="_blank" rel="noopener">Google Haritalar ↗</a></td></tr>
  </table>

  {rev_section_html}

  {llm_block}

  <h2>Konum Haritası ve 3 km Çevre Taraması</h2>
  <div class="map-box">
    <div id="digest-map" role="region" aria-label="Proje konum haritası"></div>
    <div class="map-bar"><span>{_esc(geo_caption)}</span></div>
  </div>
  {gis_section_html}

  <h2>Ham Kayıt ve Derin Teknik Ekler</h2>
  <details class="accordion">
    <summary>Resmi Duyuru Metni (Bakanlık İlanı)</summary>
    <div class="accordion-body"><blockquote>{_esc(filing.get('detail_text', ''))}</blockquote></div>
  </details>
  <details class="accordion">
    <summary>Otomatik Metin Taraması (11 Deterministik Kontrol)</summary>
    <div class="accordion-body">
      <table class="kv" style="margin-top:0;">{checks_html}</table>
      <p class="sub">Metin katmanı (OCR) bulunmayan taranmış harita ve kurum görüşü ekleri otomatik taramaya dahil edilmemiştir.</p>
    </div>
  </details>
  <details class="accordion">
    <summary>Sayfa Kaynaklı Ham Alıntılar (8 Teknik Başlık)</summary>
    <div class="accordion-body">{''.join(sig_blocks)}</div>
  </details>
  <details class="accordion">
    <summary>Belge Bölüm Haritası ({len(analysis.get('headings') or [])} başlık)</summary>
    <div class="accordion-body"><ul style="margin:0;padding-left:20px;">{headings_html or '<li style="color:var(--muted)">Yapılandırılmış bölüm başlığı tespit edilememiştir.</li>'}</ul></div>
  </details>

  <footer class="notice">
    Bu sayfa, T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'nın kamuya açık <code translate="no">eced-duyuru.csb.gov.tr</code> duyuru portalındaki kayıtlar esas alınarak bilgilendirme amacıyla hazırlanmıştır. Alıntıların tamamı 1 tabanlı PDF sayfa numarasıyla (<code translate="no">[s. N]</code>) gösterilmektedir. Yasal sürelerin ve hukuki başvuru yollarının yetkili hukukçular tarafından teyit edilmesi gerekir.
  </footer>
</main>
<script src="{LEAFLET_JS}"></script>
<script>
{THEME_JS}
{ANALYTICS_JS}
{CARTO_TILE_HELPER_JS}
(() => {{
  const trackBase = {digest_track_json};
  window.__ecedTrack('page_view', trackBase);
  let printTracked = false;
  window.addEventListener('beforeprint', () => {{
    if (printTracked) return;
    printTracked = true;
    window.__ecedTrack('digest_printed', trackBase);
  }});
  const copyBtn = document.getElementById('copy-qs-btn');
  const copyStatus = document.getElementById('copy-qs-status');
  const qsTxt = document.getElementById('qs-plain');
  if (copyBtn && qsTxt) {{
    copyBtn.addEventListener('click', async () => {{
      try {{
        await navigator.clipboard.writeText(qsTxt.value);
        copyBtn.textContent = 'Kopyalandı';
        if (copyStatus) copyStatus.textContent = 'Teknik sorular panoya kopyalandı.';
        window.__ecedTrack('copy_action', Object.assign({{}}, trackBase, {{ detail: 'hkt_questions' }}));
        setTimeout(() => (copyBtn.textContent = 'Soruları Kopyala'), 2200);
      }} catch (e) {{
        copyBtn.textContent = 'Kopyalanamadı';
        if (copyStatus) copyStatus.textContent = 'Panoya kopyalama başarısız oldu.';
      }}
    }});
  }}
  if (typeof L === 'undefined') return;
  const g = {map_payload};
  const map = L.map('digest-map').setView([g.lat, g.lon], g.zoom);
  createOsmTileLayer().addTo(map);
  if (g.precision === 'exact_pdf') {{
    L.circle([g.lat, g.lon], {{
      radius: 3000,
      color: '#0F5C6E',
      weight: 1.5,
      dashArray: '6 5',
      fillColor: '#0F5C6E',
      fillOpacity: 0.04
    }}).bindTooltip('3 km yasal referans çemberi (3573 m.20)').addTo(map);
    for (const gm of (g.gis_markers || [])) {{
      L.circleMarker([gm.lat, gm.lon], {{
        radius: 5,
        color: '#ffffff',
        fillColor: gm.color,
        fillOpacity: 0.9,
        weight: 1.5
      }}).bindPopup(gm.label).on('popupopen', () => {{
        window.__ecedTrack('map_interacted', Object.assign({{}}, trackBase, {{ detail: 'digest_gis_popup' }}));
      }}).addTo(map);
    }}
  }}
  if (g.precision === 'exact_pdf' && g.points.length > 1) {{
    const latlngs = g.points.map(p => [p[0], p[1]]);
    const poly = L.polyline(latlngs, {{ color: '#0F5C6E', weight: 3, opacity: 0.88 }}).addTo(map);
    for (const ll of latlngs.slice(0, 30)) {{
      L.circleMarker(ll, {{ radius: 4, color: '#ffffff', fillColor: '#B91C1C', fillOpacity: 0.92, weight: 1 }}).addTo(map);
    }}
    map.fitBounds(poly.getBounds().pad(0.25));
  }} else {{
    L.circleMarker([g.lat, g.lon], {{
      radius: g.precision === 'exact_pdf' ? 8 : 11,
      color: '#ffffff',
      fillColor: g.precision === 'exact_pdf' ? '#B91C1C' : '#0F5C6E',
      fillOpacity: g.precision === 'exact_pdf' ? 0.92 : 0.45,
      weight: 2
    }}).bindPopup(g.label).addTo(map).openPopup();
  }}
}})();
</script>
</body>
</html>
"""


def build_rss(filings: list[dict[str, Any]], digests_index: set[str], site_url: str) -> str:
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "Türkiye e-ÇED İzleme Platformu"
    ET.SubElement(channel, "link").text = site_url
    ET.SubElement(channel, "description").text = (
        "T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'nın 81 ildeki kamuya açık e-ÇED duyuruları, "
        "10 günlük askı ve 30 günlük İYUK Madde 20/A süre takibi, belge revizyon arşivi ve sayfa kaynaklı teknik ön özetler."
    )
    ET.SubElement(channel, "language").text = "tr"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))

    for f in filings[:80]:
        docs = f.get("documents") or []
        doc_meta = docs[0] if docs else {}
        filing_id = doc_meta.get("filing_id")
        portal_url = doc_meta.get("portal_doc_url") or "https://eced-duyuru.csb.gov.tr/eced-prod/duyurular.xhtml"
        pdf_url = doc_meta["pdf_urls"][0]["url"] if doc_meta.get("pdf_urls") else None

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = (
            f"[{f['province']}/{f['district']}] {f['decision_type']} ({f['project_type']}) — {f['project_name']}"
        )
        if filing_id and filing_id in digests_index and site_url.startswith("http"):
            ET.SubElement(item, "link").text = f"{site_url.rstrip('/')}/digests/{filing_id}.html"
        else:
            ET.SubElement(item, "link").text = portal_url

        guid = ET.SubElement(item, "guid", isPermaLink="false")
        guid.text = f.get("filing_key") or portal_url

        ann_iso = f.get("announcement_date")
        if ann_iso:
            dt = datetime.fromisoformat(ann_iso).replace(tzinfo=timezone.utc)
            ET.SubElement(item, "pubDate").text = format_datetime(dt)

        clocks_txt = "; ".join(
            f"{c['kind']}: {c['deadline']} ({c['days_remaining']} gün kaldı)"
            if c.get("deadline")
            else c["kind"]
            for c in f.get("statutory_clocks") or []
        )
        desc_parts = [
            f"Proje Sahibi: {f.get('project_owner', '')}",
            f"Sektör: {f.get('sector', '')} / {f.get('sub_sector', '')} ({f.get('project_type', '')})",
            f"Yasal Süreler: {clocks_txt or 'Belirtilmemiş'}",
            f"Resmi Kayıt: {portal_url}",
        ]
        if pdf_url:
            desc_parts.append(f"Resmi PDF: {pdf_url}")
        if filing_id and filing_id in digests_index:
            desc_parts.append(f"Sayfa Kaynaklı Ön Özet: {site_url.rstrip('/')}/digests/{filing_id}.html")
        if f.get("detail_text"):
            desc_parts.append("")
            desc_parts.append(f["detail_text"])
        ET.SubElement(item, "description").text = "\n".join(desc_parts)

    ET.indent(rss, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(rss, encoding="unicode")


def render_guide_html(site_url: str = DEFAULT_SITE_URL) -> str:
    return f"""<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
{_head_assets_html("")}
{_canonical_head_html(site_url, "rehber")}
  <title>Kullanım Rehberi — Türkiye e-ÇED İzleme Platformu</title>
  <style>{BASE_CSS}</style>
</head>
<body data-page="guide">
{_topbar_html('guide')}
<main id="main-content" class="wrap narrow guide-prose">
  <header style="margin-bottom:16px;">
    <h1>Kullanım Rehberi</h1>
    <p class="sub">Platformun kapsamı, amacı, temel kullanım özellikleri ve veri sınırları hakkında kısa kılavuz.</p>
  </header>

  <nav class="guide-toc" aria-label="Sayfa içi bağlantılar">
    <a href="#amac">1. Kapsam ve Amaç</a>
    <a href="#kullanim">2. Kullanım</a>
    <a href="#sureler">3. Yasal Süreler</a>
    <a href="#sinirlar">4. Veri Sınırları</a>
  </nav>

  <h2 id="amac">1. Bu platform nedir ve neden vardır?</h2>
  <p><strong>Türkiye e-ÇED İzleme Platformu</strong>, T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'nın kamuya açık ÇED duyuru portalında (<code translate="no">eced-duyuru.csb.gov.tr</code>) 81 il için yayımlanan başvuru, toplantı ve karar ilanlarını düzenli olarak derleyen bağımsız ve açık kaynaklı bir izleme aracıdır.</p>
  <p>Resmi e-ÇED portalında yayımlanan Proje Tanıtım Dosyaları (PTD) ve ÇED Raporları çoğu zaman yüzlerce sayfa uzunluğundadır; buna karşılık halkın görüş bildirme veya idari yargıya başvurma süreleri oldukça kısadır (10 veya 30 takvim günü). Platformun amacı, bu kamuya açık kayıtları tek bir arayüzde aranabilir hale getirmek, yasal süreleri otomatik hesaplamak, belge değişikliklerini kayıt altına almak ve birincil PDF dosyalarına hızlı erişim sağlamaktır.</p>

  <h2 id="kullanim">2. Nasıl kullanılır?</h2>
  <table class="kv">
    <tr><th scope="row">Arama ve Filtreleme</th><td>Ana sayfada il, hukuki aşama, dosya numarası, proje adı, şirket veya sektör üzerinden arama yapabilirsiniz. Liste varsayılan olarak <strong>yasal süresi en erken dolacak</strong> dosyalardan başlayarak sıralanır. <strong>Bağlantıyı Kopyala</strong> düğmesiyle seçili filtreleri doğrudan bağlantı (URL) olarak paylaşabilirsiniz.</td></tr>
    <tr><th scope="row">Harita Görünümü</th><td>Haritadaki noktalar aktif filtrelere göre anlık güncellenir. Beyaz çerçeveli noktalar doğrudan PDF metninden çıkarılmış kesin koordinatları, yarı saydam noktalar ise koordinat tablosu okunamayan dosyaların yaklaşık il merkezini gösterir. Satır içindeki <strong>Haritada göster</strong> düğmesi ilgili dosyanın konumuna odaklanır.</td></tr>
    <tr><th scope="row">Ön Özet Sayfaları</th><td>Her dosyanın özet sayfası; proje üstverilerini, yasal süre bilgisini, haritayı, sayfa numaralı (<code translate="no">[s. N]</code>) otomatik ön incelemeyi ve doğrudan resmi PDF bağlantısını bir arada sunar. Sayfalar <strong>Yazdır / PDF</strong> düğmesiyle mahkeme dosyasına uygun biçimde yazdırılabilir veya ham Markdown (<code translate="no">.md</code>) olarak indirilebilir.</td></tr>
    <tr><th scope="row">Sürüm ve Süreç Takibi</th><td>İncelenen her PDF dosyasının SHA-256 özeti, sayfa sayısı ve yükleme tarihi arşivlenir. Aynı dosya numarasında yeni aşama ilan edildiğinde süreç zaman çizelgesi oluşturulur; PDF değiştirildiğinde veya aynı bölgede/ruhsatta bağlantılı kayıt tespit edildiğinde ilgili dosyalar birbirine bağlanır.</td></tr>
    <tr><th scope="row">3 km Çevre Taraması</th><td>Kesin koordinat çıkarılabilen dosyalarda, OpenStreetMap verisi üzerinden proje çevresindeki 3 km yarıçap içinde yer alan yerleşim, su kaynağı, orman, korunan alan ve tarım/zeytinlik kayıtları referans amaçlı listelenir.</td></tr>
    <tr><th scope="row">RSS 2.0 Akışı</th><td>Güncel duyuruları siteyi düzenli ziyaret etmeden takip etmek için <code translate="no">feed.xml</code> akışını herhangi bir RSS okuyucusuna ekleyebilirsiniz.</td></tr>
  </table>

  <h2 id="sureler">3. Duyuru Aşamaları ve Yasal Süreler</h2>
  <p class="sub">Platformdaki süre sayaçları ÇED Yönetmeliği (31907 RG ve güncel değişiklikler) ile 2577 sayılı İYUK hükümlerine göre bilgilendirme amaçlı hesaplanır:</p>
  <table class="kv">
    <tr><th scope="row">ÇED Süreci Başlayan (m. 8 / m. 16)</th><td>Proje başvurusunun alındığını ve inceleme sürecinin başladığını gösteren erken aşama ilanıdır. Kesin bir 10 günlük düşme süresi doğurmaz; karar verilinceye kadar yazılı görüş iletilebilir.</td></tr>
    <tr><th scope="row">HKT (m. 9) ve İDK (m. 11–12)</th><td>Halkın Katılımı Toplantısı (HKT) ile İnceleme Değerlendirme Komisyonu (İDK) toplantı duyurularıdır. İlan metninde toplantı tarihi yer alıyorsa sayaç bu tarihe göre hesaplanır.</td></tr>
    <tr><th scope="row">Nihai ÇED Askı Süresi (m. 14)</th><td>İDK tarafından son şekli verilen Ek-1 Nihai ÇED Raporu, kamuoyunun görüş ve önerileri için <strong>10 takvim günü</strong> süreyle askıda ilan edilir.</td></tr>
    <tr><th scope="row">Nihai Kararlar (İYUK m. 20/A)</th><td><em>ÇED Olumlu</em>, <em>ÇED Olumlu (Kapsam Ek-2)</em> veya <em>ÇED Gerekli Değildir</em> kararlarına karşı idari yargıda dava açma süresi ilan tarihinden itibaren <strong>30 takvim günüdür</strong>. 2577 sayılı İYUK Madde 11 kapsamında idareye yapılan başvurular bu süreyi durdurmaz.</td></tr>
  </table>

  <h2 id="sinirlar">4. Veri Kaynakları ve Sınırlar</h2>
  <ul>
    <li><strong>Birincil kaynak:</strong> Tüm kayıtlar ve PDF bağlantıları Bakanlığın kamuya açık <code translate="no">eced-duyuru.csb.gov.tr</code> portalından alınır; platform resmi bir kurum değildir.</li>
    <li><strong>Metin ve OCR sınırı:</strong> Otomatik tarama yalnızca metin katmanı içeren PDF sayfalarını okur. Taranmış görüntü veya harita eklerinin sayısı raporda ayrıca belirtilir.</li>
    <li><strong>Otomatik ön özetler:</strong> Yapay zeka destekli özetler, resmi PDF'ten seçilen sayfalara dayanır ve tüm ifadeler <code translate="no">[s. N]</code> sayfa numarasıyla verilir. Hata veya eksiklik barındırabileceğinden her bulgunun doğrudan resmi PDF üzerinden doğrulanması gerekir.</li>
    <li><strong>OpenStreetMap verisi:</strong> 3 km çevre taraması gönüllü harita verisine dayanır; kadastro, tapu veya resmi koruma sınırı yerine geçmez.</li>
  </ul>

  <footer class="notice">
    <strong>Yasal Bilgilendirme:</strong> Bu platform yalnızca kamuya açık verilerin erişilebilirliğini artırmak amacıyla hazırlanmıştır ve hukuki danışmanlık niteliği taşımaz. Kesin yasal sürelerin, mevzuat hükümlerinin ve başvuru koşullarının ilgili resmi kaynaklar ve hukukçular tarafından teyit edilmesi gerekir.
  </footer>
</main>
<script>
{THEME_JS}
{ANALYTICS_JS}
window.__ecedTrack('page_view', {{ page: 'guide' }});
</script>
</body>
</html>
"""


def _urgency_rank_value(filing: dict[str, Any]) -> int:
    """Numeric rank for urgency sorting (lower = more urgent)."""
    clocks = filing.get("statutory_clocks") or []
    hard_days = [
        c["days_remaining"]
        for c in clocks
        if c.get("code") in ("iyuk_20a", "aski_10d")
        and c.get("days_remaining") is not None
        and c["days_remaining"] >= 0
    ]
    if hard_days:
        return min(hard_days)
    meeting_days = [
        c["days_remaining"]
        for c in clocks
        if c.get("code") in ("hkt", "idk")
        and c.get("days_remaining") is not None
        and c["days_remaining"] >= 0
    ]
    if meeting_days:
        return 200 + min(meeting_days)
    if any(c.get("code") in ("hkt", "idk") and c.get("days_remaining") is None for c in clocks):
        return 500
    if any(c.get("code") == "process_open" for c in clocks):
        return 800
    return 10000


def _urgency_sort_key(filing: dict[str, Any]) -> tuple[int, str]:
    ann = filing.get("announcement_date") or "0000-00-00"
    inv_date = "".join(chr(ord("9") - ord(ch) + ord("0")) if ch.isdigit() else ch for ch in ann)
    return (_urgency_rank_value(filing), inv_date)


def _format_rev_inline(rev_entry: dict[str, Any] | None) -> str:
    if not rev_entry or not rev_entry.get("has_audit_alert"):
        return ""
    bits: list[str] = []
    diff = rev_entry.get("latest_pdf_diff")
    if diff:
        bits.append(f"<strong>PDF Farkı (v{diff['from_version']}→v{diff['to_version']}):</strong> {_esc(diff['summary_tr'])}")
    tl = rev_entry.get("timeline") or []
    if len(tl) >= 2:
        chain = " → ".join(f"{t['announcement_date_tr']} {t['decision_type']}" for t in tl[-3:])
        bits.append(f"<strong>Süreç:</strong> {_esc(chain)}")
    rel = rev_entry.get("related_filings") or []
    if rel:
        rel_str = ", ".join(f"#{r['filing_id']} ({r['decision_type']})" for r in rel[:3])
        bits.append(f"<strong>İlişkili:</strong> {_esc(rel_str)}")
    if "circular_2009_7" in (rev_entry.get("flags") or []):
        bits.append("<strong>2009/7 / yargı sonrası</strong> ibaresi tespit edildi")
    if not bits:
        return ""
    return f'<div class="rev-inline">{" &nbsp;·&nbsp; ".join(bits)}</div>'


def build_site(
    filings: list[dict[str, Any]],
    *,
    digests_dir: Path,
    docs_dir: Path,
    site_url: str = DEFAULT_SITE_URL,
    max_cards: int = 300,
    revisions_out: Path | None = None,
    gis_cache: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    docs_dir.mkdir(parents=True, exist_ok=True)
    docs_digests = docs_dir / "digests"
    docs_digests.mkdir(parents=True, exist_ok=True)
    gis_cache = gis_cache or {}

    digests_map: dict[str, dict[str, Any]] = {}
    digests_index: set[str] = set()
    llm_summaries: dict[str, dict[str, Any]] = {}
    geo_by_fid: dict[str, dict[str, Any]] = {}
    gis_by_fid: dict[str, dict[str, Any]] = {}
    gis_alerts_by_fid: dict[str, list[dict[str, Any]]] = {}

    if digests_dir.exists():
        for json_file in sorted(digests_dir.glob("*_analysis.json")):
            try:
                saved = json.loads(json_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            fid = json_file.name.replace("_analysis.json", "")
            digests_map[fid] = saved
            digests_index.add(fid)
            if saved.get("llm_synthesis") and saved["llm_synthesis"].get("result"):
                llm_summaries[fid] = saved["llm_synthesis"]
            if saved.get("analysis") and saved["analysis"].get("geo"):
                g = saved["analysis"]["geo"]
                geo_by_fid[fid] = g
                if g.get("precision") == "exact_pdf" and g.get("lat") is not None and g.get("lon") is not None:
                    ck = coord_cache_key(float(g["lat"]), float(g["lon"]))
                    if ck in gis_cache:
                        gis_by_fid[fid] = gis_cache[ck]
                        gis_alerts_by_fid[fid] = detect_spatial_omissions(
                            gis_cache[ck],
                            (saved.get("analysis") or {}).get("audit_checks"),
                        )

    rev_index = build_revision_index(filings, digests_map)
    if revisions_out is not None:
        revisions_out.parent.mkdir(parents=True, exist_ok=True)
        revisions_out.write_text(
            json.dumps(rev_index, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    for fid, saved in sorted(digests_map.items()):
        md_src = digests_dir / f"{fid}_digest.md"
        md_dst_name = f"{fid}.md"
        if md_src.exists():
            shutil.copyfile(md_src, docs_digests / md_dst_name)
        rev_entry = rev_index["by_filing_id"].get(fid)
        html_out = render_digest_html(saved, md_dst_name, rev_entry=rev_entry, gis_entry=gis_by_fid.get(fid), site_url=site_url)
        (docs_digests / f"{fid}.html").write_text(html_out, encoding="utf-8")

    recent_pool = filings[:max_cards]
    shown_filings = sorted(recent_pool, key=_urgency_sort_key)
    total = len(shown_filings)
    prov_counts = Counter(f.get("province", "") for f in shown_filings if f.get("province"))
    provinces_present = sorted(prov_counts.keys())
    active_count = sum(
        1
        for f in shown_filings
        if any(
            c.get("days_remaining") is None or c.get("days_remaining", -1) >= 0
            for c in f.get("statutory_clocks") or []
        )
    )
    ek1_count = sum(1 for f in shown_filings if f.get("project_type") == "Ek-1")
    digested_count = sum(
        1
        for f in shown_filings
        if (f.get("documents") or [{}])[0].get("filing_id") in digests_index
    )

    cards_html: list[str] = []
    map_items: list[dict[str, Any]] = []
    exact_geo_count = 0
    rev_alert_cards = 0

    for idx, f in enumerate(shown_filings):
        docs = f.get("documents") or []
        doc_meta = docs[0] if docs else {}
        fid = doc_meta.get("filing_id") or ""
        portal_url = doc_meta.get("portal_doc_url") or ""
        pdf_url = doc_meta["pdf_urls"][0]["url"] if doc_meta.get("pdf_urls") else ""
        has_digest = fid in digests_index
        clock = _best_active_clock(f)
        urgency_rank = _urgency_rank_value(f)
        is_urgent = urgency_rank <= 7
        is_active = any(
            c.get("days_remaining") is None or c.get("days_remaining", -1) >= 0
            for c in f.get("statutory_clocks") or []
        )
        is_ek1 = f.get("project_type") == "Ek-1"
        stage_bucket = _stage_filter_bucket(f)

        rev_entry = rev_index["by_filing_key"].get(f.get("filing_key", "")) or rev_index["by_filing_id"].get(fid)
        has_rev_alert = bool(rev_entry and rev_entry.get("has_audit_alert"))
        if has_rev_alert:
            rev_alert_cards += 1

        geo = geo_by_fid.get(fid)
        if geo and geo.get("precision") == "exact_pdf" and geo.get("lat") and geo.get("lon"):
            lat, lon = geo["lat"], geo["lon"]
            precision = "exact_pdf"
            exact_geo_count += 1
        else:
            lat, lon = province_centroid(f.get("province", ""), jitter_key=f.get("filing_key") or str(idx))
            precision = "province_centroid"

        gis_alerts = gis_alerts_by_fid.get(fid) or []
        gis_high_badge = (
            '<span class="badge urgent">3 km Mekânsal Uyarı</span>'
            if any(a.get("severity") == "high" for a in gis_alerts)
            else ""
        )

        search_blob = " ".join(
            [
                f.get("province", ""),
                f.get("district", ""),
                f.get("project_name", ""),
                f.get("project_owner", ""),
                f.get("sector", ""),
                f.get("sub_sector", ""),
                f.get("decision_type", ""),
                f.get("detail_text", ""),
                fid,
                " ".join(rev_entry.get("flags") or []) if rev_entry else "",
                " ".join(a.get("title", "") for a in gis_alerts),
            ]
        ).lower()

        actions: list[str] = []
        if has_digest:
            actions.append(f'<a class="btn-primary" href="digests/{_esc(fid)}.html" data-card-action="digest">Ön Özeti Aç →</a>')
            if pdf_url:
                actions.append(f'<a class="quiet-link" href="{_esc(pdf_url)}" target="_blank" rel="noopener" data-card-action="pdf">Resmi PDF ↗</a>')
            if portal_url:
                actions.append(f'<a class="quiet-link" href="{_esc(portal_url)}" target="_blank" rel="noopener" data-card-action="portal">e-ÇED ↗</a>')
            actions.append(f'<a class="quiet-link" href="digests/{_esc(fid)}.md" data-card-action="md">Markdown</a>')
        else:
            if pdf_url:
                actions.append(f'<a class="btn-secondary" href="{_esc(pdf_url)}" target="_blank" rel="noopener" data-card-action="pdf">Resmi PDF ↗</a>')
            if portal_url:
                actions.append(f'<a class="quiet-link" href="{_esc(portal_url)}" target="_blank" rel="noopener" data-card-action="portal">e-ÇED Kaydı #{_esc(fid)} ↗</a>')
        actions.append(f'<button type="button" class="quiet-link" data-focus-map="{idx}">Haritada göster</button>')

        llm_info = llm_summaries.get(fid)
        llm_badge = ""
        body_html = ""
        if llm_info:
            lres = llm_info["result"]
            high_flags = sum(1 for rf in lres.get("red_flags") or [] if rf.get("severity") == "high")
            total_flags = len(lres.get("red_flags") or [])
            if high_flags:
                llm_badge = f'<span class="badge urgent">{high_flags} yüksek / {total_flags} bulgu</span>'
            else:
                llm_badge = f'<span class="badge ok">{total_flags} bulgu</span>'
            body_html = f'<p class="summary-clamp">{_esc(lres.get("executive_summary_tr", ""))}</p>'
        else:
            raw_det = (f.get("detail_text") or "").strip()
            if raw_det:
                body_html = f'<p class="summary-clamp muted">{_esc(raw_det[:260])}</p>'

        title_text = _esc(f.get("project_name", ""))
        if has_digest:
            title_html = f'<a href="digests/{_esc(fid)}.html" data-card-action="digest">{title_text}</a>'
        elif portal_url:
            title_html = f'<a href="{_esc(portal_url)}" target="_blank" rel="noopener" data-card-action="portal">{title_text}</a>'
        else:
            title_html = title_text

        ctx_parts = [
            f'<span class="ctx-loc">{_esc(f.get("province", ""))} / {_esc(f.get("district", ""))}</span>',
            f'<span class="{"ctx-ek1" if is_ek1 else ""}">{_esc(f.get("project_type", ""))}</span>',
            f'<span>{_esc(f.get("sector", ""))}</span>',
        ]
        if precision == "exact_pdf":
            ctx_parts.append('<span class="ctx-geo">PDF Koordinatı</span>')
        ctx_left_html = '<span class="ctx-sep" aria-hidden="true">·</span>'.join(ctx_parts)

        map_items.append(
            {
                "idx": idx,
                "fid": fid,
                "lat": lat,
                "lon": lon,
                "precision": precision,
                "color": _marker_color(f, has_digest),
                "province": f.get("province", ""),
                "district": f.get("district", ""),
                "title": (
                    (f.get("project_name") or "")[:117].rstrip() + "…"
                    if len(f.get("project_name") or "") > 120
                    else (f.get("project_name") or "")
                ),
                "stage": f.get("decision_type", ""),
                "stage_bucket": stage_bucket,
                "annex": f.get("project_type", ""),
                "date": f.get("announcement_date_tr", ""),
                "digest_url": f"digests/{fid}.html" if has_digest else None,
                "portal_url": portal_url or None,
            }
        )

        cards_html.append(
            f"""<article class="docket-row"
  data-idx="{idx}"
  data-fid="{_esc(fid)}"
  data-urgency="{urgency_rank}"
  data-date="{_esc(f.get('announcement_date') or '0000-00-00')}"
  data-province="{_esc(f.get('province', ''))}"
  data-stage="{_esc(stage_bucket)}"
  data-active="{'1' if is_active else '0'}"
  data-digest="{'1' if has_digest else '0'}"
  data-rev="{'1' if has_rev_alert else '0'}"
  data-exactgeo="{'1' if precision == 'exact_pdf' else '0'}"
  data-annex="{_esc(f.get('project_type', ''))}"
  data-search="{_esc(search_blob)}">
  {_clock_cell_html(f, clock)}
  <div class="row-body">
    <div class="card-ctx">
      <div class="ctx-left">{ctx_left_html}</div>
      <div class="ctx-right" translate="no">{f'#{_esc(fid)} · ' if fid else ''}{_esc(f.get('announcement_date_tr', ''))}</div>
    </div>
    <h2 class="title" style="border-top:none;padding-top:0;margin:0;font-size:0.97rem;">{title_html}</h2>
    <div class="owner-line">{_esc(f.get('project_owner', ''))}</div>
    <div class="badges">
      <span class="badge">{_esc(f.get('decision_type', ''))}</span>
      {llm_badge}
      {_revision_badges_html(rev_entry)}
      {gis_high_badge}
    </div>
    {body_html}
    {_format_rev_inline(rev_entry)}
    <div class="actions">{''.join(actions)}</div>
  </div>
</article>"""
        )

    prov_options = "\n".join(
        f'<option value="{_esc(p)}">{_esc(p)} ({prov_counts[p]})</option>'
        for p in provinces_present
    )

    urgent_7d_count = sum(1 for f in shown_filings if _urgency_rank_value(f) <= 7)
    built_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    map_json = json.dumps(map_items, ensure_ascii=False)

    index_html = f"""<!doctype html>
<html lang="tr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
{_head_assets_html("")}
{_canonical_head_html(site_url, "")}
  <title>Türkiye e-ÇED İzleme Platformu — 81 İl Yasal Süre ve Revizyon Takibi</title>
  <link rel="alternate" type="application/rss+xml" title="Türkiye e-ÇED İzleme RSS" href="feed.xml" />
  <link rel="stylesheet" href="{LEAFLET_CSS}" />
  <style>{BASE_CSS}</style>
</head>
<body data-page="index">
{_topbar_html('index')}
<main id="main-content" class="wrap">
  <header class="masthead">
    <div class="masthead-left">
      <h1>Türkiye e-ÇED İzleme Platformu</h1>
      <p class="sub">81 ildeki kamuya açık ÇED duyuruları, 10/30 günlük yasal süreler, SHA-256 PDF revizyon takibi ve sayfa kaynaklı teknik ön özetler.</p>
    </div>
    <div class="masthead-right">
      <span>Güncelleme: <code translate="no">{_esc(built_at)}</code></span>
      <a class="btn-secondary" href="rehber.html" data-track-event="guide_opened" data-track-detail="hero">Kullanım Rehberi →</a>
    </div>
  </header>

  <section class="kpi-strip" aria-label="Özet göstergeler">
    <span class="kpi-cell"><strong>{total}</strong> duyuru ({len(provinces_present)} il)</span>
    <span class="kpi-cell urgent"><strong>{urgent_7d_count}</strong> ≤7g acil süre</span>
    <span class="kpi-cell accent"><strong>{active_count}</strong> aktif yasal süre</span>
    <span class="kpi-cell"><strong>{ek1_count}</strong> Ek-1</span>
    <span class="kpi-cell"><strong>{digested_count}</strong> ön özet hazır</span>
    <span class="kpi-cell rev"><strong>{rev_alert_cards}</strong> revizyon / süreç</span>
  </section>

  <section class="map-box" id="map-box">
    <div class="map-bar">
      <div class="map-legend-inline">
        <strong>Harita</strong>
        <span><span class="dot" style="background:#B91C1C" aria-hidden="true"></span>≤7g acil</span>
        <span><span class="dot" style="background:#924D07" aria-hidden="true"></span>8–15g / HKT-İDK</span>
        <span><span class="dot" style="background:#146340" aria-hidden="true"></span>&gt;15g aktif</span>
        <span><span class="dot" style="background:#0F5C6E" aria-hidden="true"></span>m. 8/16</span>
        <span><span class="dot" style="background:#596875" aria-hidden="true"></span>Süresi doldu</span>
      </div>
      <button type="button" class="ghost-btn" id="map-toggle" aria-expanded="true" aria-controls="map">Haritayı Gizle</button>
    </div>
    <div id="map" role="region" aria-label="Türkiye 81 il e-ÇED duyuru haritası"></div>
  </section>

  <section class="controls-panel" aria-label="Arama ve filtreler">
    <div class="controls-row">
      <label for="q" class="visually-hidden">Duyurularda ara</label>
      <input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="İl, ilçe, proje adı, şirket, sektör veya #ID ara…" />
      <select id="prov" name="il" class="filter-select" aria-label="İl filtresi">
        <option value="">Tüm İller ({len(provinces_present)})</option>
        {prov_options}
      </select>
      <select id="sort" name="sira" class="filter-select" aria-label="Sıralama ölçütü">
        <option value="urgent" selected>Sırala: En acil süre</option>
        <option value="newest">Sırala: En yeni</option>
        <option value="rev">Sırala: Revizyon / süreç</option>
        <option value="digest">Sırala: Ön özetliler</option>
        <option value="ek1">Sırala: Ek-1 öncelikli</option>
      </select>
      <button type="button" class="ghost-btn" id="adv-toggle" aria-expanded="false" aria-controls="adv-row">Gelişmiş ▾</button>
    </div>
    <div class="controls-row advanced-row" id="adv-row">
      <select id="stage" name="asama" class="filter-select" aria-label="Aşama filtresi">
        <option value="">Tüm Hukuki Aşamalar</option>
        <option value="iyuk_20a">İYUK 20/A (30 gün)</option>
        <option value="aski_10d">Madde 14 Askı (10 gün)</option>
        <option value="hkt_idk">HKT / İDK Toplantısı</option>
        <option value="process_open">Karar Öncesi (m. 8/16)</option>
        <option value="iptal_iade">İptal / İade</option>
      </select>
      <span class="sub" style="font-size:0.8rem;">Beyaz çerçeveli harita noktaları PDF metninden çıkarılmış kesin koordinatları gösterir.</span>
    </div>
    <div class="controls-row">
      <div class="seg-group" role="group" aria-label="Hızlı filtreler">
        <button class="seg-btn active" data-filter="all" type="button" aria-pressed="true">Tümü</button>
        <button class="seg-btn" data-filter="active" type="button" aria-pressed="false">Aktif Süreler</button>
        <button class="seg-btn" data-filter="digest" type="button" aria-pressed="false">Ön Özeti Hazır</button>
        <button class="seg-btn" data-filter="ek1" type="button" aria-pressed="false">Ek-1</button>
        <button class="seg-btn rev-seg" data-filter="rev" type="button" aria-pressed="false">Revizyon / Süreç ({rev_alert_cards})</button>
      </div>
      <div class="ctrl-right">
        <span id="share-status" class="visually-hidden" aria-live="polite"></span>
        <button class="ghost-btn" id="share-btn" type="button">Bağlantıyı Kopyala</button>
        <button class="ghost-btn" id="reset-btn" type="button" style="display:none;">Sıfırla</button>
      </div>
    </div>
  </section>

  <div class="list-meta">
    <span id="count" aria-live="polite">Toplam {total} duyuru</span>
    <span id="page-info"></span>
  </div>
  <div class="docket-ledger" id="cards">
    {''.join(cards_html)}
  </div>
  <div class="pager" id="pager" style="display:none;">
    <button type="button" id="load-more-btn">Daha fazla göster</button>
    <button type="button" class="pager-all" id="show-all-btn">Tümünü göster</button>
  </div>

  <footer class="notice">
    <strong>Yasal Bilgilendirme:</strong> Tüm kayıtlar T.C. Çevre, Şehircilik ve İklim Değişikliği Bakanlığı'nın kamuya açık e-ÇED duyuru portalından alınmaktadır. İYUK Madde 20/A uyarınca ÇED kararlarına karşı iptal davası süresi <strong>30 gündür</strong> ve <em>İYUK Madde 11 başvuruları bu süreyi durdurmaz</em>. Kesin tarih ve süreçler için hukukçulara danışınız.
  </footer>
</main>
<script src="{LEAFLET_JS}"></script>
<script>
{THEME_JS}
{ANALYTICS_JS}
{CARTO_TILE_HELPER_JS}
(() => {{
  const PAGE_SIZE = 20;
  const cardsContainer = document.getElementById('cards');
  const cards = [...document.querySelectorAll('#cards article')];
  const pills = [...document.querySelectorAll('button.seg-btn')];
  const q = document.getElementById('q');
  const prov = document.getElementById('prov');
  const stageSel = document.getElementById('stage');
  const sortSel = document.getElementById('sort');
  const advToggle = document.getElementById('adv-toggle');
  const advRow = document.getElementById('adv-row');
  const resetBtn = document.getElementById('reset-btn');
  const shareBtn = document.getElementById('share-btn');
  const shareStatus = document.getElementById('share-status');
  const countEl = document.getElementById('count');
  const pageInfoEl = document.getElementById('page-info');
  const pagerEl = document.getElementById('pager');
  const loadMoreBtn = document.getElementById('load-more-btn');
  const showAllBtn = document.getElementById('show-all-btn');
  const mapBox = document.getElementById('map-box');
  const mapToggle = document.getElementById('map-toggle');
  const mapItems = {map_json};
  const mapItemByIdx = new Map(mapItems.map(it => [it.idx, it]));
  const markerByIdx = new Map();
  let mode = 'all';
  let pageLimit = PAGE_SIZE;

  function setModeUi(nextMode) {{
    mode = nextMode;
    pills.forEach(x => {{
      const isAct = x.dataset.filter === nextMode;
      x.classList.toggle('active', isAct);
      x.setAttribute('aria-pressed', isAct ? 'true' : 'false');
    }});
  }}

  // Restore filters from shareable URL query params (?il=...&filtre=...&q=...&asama=...&sira=...)
  const params = new URLSearchParams(window.location.search);
  if (params.get('q')) q.value = params.get('q');
  if (params.get('il')) prov.value = params.get('il');
  if (params.get('asama')) {{
    stageSel.value = params.get('asama');
    advRow.classList.add('open');
    advToggle.setAttribute('aria-expanded', 'true');
    advToggle.textContent = 'Gelişmiş ▴';
  }}
  if (params.get('sira')) sortSel.value = params.get('sira');
  if (params.get('filtre')) {{
    const fm = params.get('filtre');
    if (['all', 'active', 'digest', 'ek1', 'rev'].includes(fm)) {{
      setModeUi(fm);
    }}
  }}

  function syncUrl() {{
    const p = new URLSearchParams();
    if (q.value.trim()) p.set('q', q.value.trim());
    if (prov.value) p.set('il', prov.value);
    if (mode !== 'all') p.set('filtre', mode);
    if (stageSel.value) p.set('asama', stageSel.value);
    if (sortSel.value !== 'urgent') p.set('sira', sortSel.value);
    const qs = p.toString();
    const next = qs ? `${{window.location.pathname}}?${{qs}}` : window.location.pathname;
    window.history.replaceState(null, '', next);
  }}

  let map = null;
  let layerGroup = null;
  if (typeof L !== 'undefined') {{
    map = L.map('map').setView([39.0, 35.2], 6);
    createOsmTileLayer().addTo(map);
    layerGroup = L.layerGroup().addTo(map);
  }}

  // Collapsible map state persisted in localStorage
  try {{
    if (localStorage.getItem('eced_map_hidden') === '1') {{
      mapBox.classList.add('collapsed');
      mapToggle.textContent = 'Haritayı Göster';
      mapToggle.setAttribute('aria-expanded', 'false');
    }}
  }} catch {{}}
  mapToggle.addEventListener('click', () => {{
    const collapsed = mapBox.classList.toggle('collapsed');
    mapToggle.textContent = collapsed ? 'Haritayı Göster' : 'Haritayı Gizle';
    mapToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
    try {{ localStorage.setItem('eced_map_hidden', collapsed ? '1' : '0'); }} catch {{}}
    window.__ecedTrack('map_interacted', {{ page: 'index', detail: collapsed ? 'toggle_hide' : 'toggle_show' }});
    if (!collapsed && map) {{
      setTimeout(() => map.invalidateSize(), 60);
    }}
  }});

  advToggle.addEventListener('click', () => {{
    const open = advRow.classList.toggle('open');
    advToggle.textContent = open ? 'Gelişmiş ▴' : 'Gelişmiş ▾';
    advToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  }});

  function sortCards() {{
    const s = sortSel.value;
    cards.sort((a, b) => {{
      const ua = Number(a.dataset.urgency);
      const ub = Number(b.dataset.urgency);
      const da = a.dataset.date;
      const db = b.dataset.date;
      if (s === 'newest') {{
        if (db !== da) return db.localeCompare(da);
        return ua - ub;
      }}
      if (s === 'rev') {{
        const ra = Number(b.dataset.rev) - Number(a.dataset.rev);
        if (ra !== 0) return ra;
        if (ua !== ub) return ua - ub;
        return db.localeCompare(da);
      }}
      if (s === 'digest') {{
        const ha = Number(b.dataset.digest) - Number(a.dataset.digest);
        if (ha !== 0) return ha;
        if (ua !== ub) return ua - ub;
        return db.localeCompare(da);
      }}
      if (s === 'ek1') {{
        const ea = (b.dataset.annex === 'Ek-1' ? 1 : 0) - (a.dataset.annex === 'Ek-1' ? 1 : 0);
        if (ea !== 0) return ea;
        if (ua !== ub) return ua - ub;
        return db.localeCompare(da);
      }}
      if (ua !== ub) return ua - ub;
      return db.localeCompare(da);
    }});
    for (const c of cards) cardsContainer.appendChild(c);
  }}

  function escHtml(s) {{
    return String(s || '').replace(/[&<>"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m]));
  }}

  function renderMap(matchedIdxSet) {{
    if (!layerGroup) return;
    layerGroup.clearLayers();
    markerByIdx.clear();
    const bounds = [];
    for (const item of mapItems) {{
      if (!matchedIdxSet.has(item.idx)) continue;
      const isExact = item.precision === 'exact_pdf';
      const marker = L.circleMarker([item.lat, item.lon], {{
        radius: isExact ? 7 : 5.5,
        color: isExact ? '#ffffff' : item.color,
        weight: isExact ? 2 : 1,
        fillColor: item.color,
        fillOpacity: isExact ? 0.92 : 0.54
      }});
      const links = [];
      if (item.digest_url) links.push(`<a href="${{item.digest_url}}" data-track-event="digest_opened" data-track-page="index" data-track-fid="${{escHtml(item.fid)}}" data-track-prov="${{escHtml(item.province)}}" data-track-stage="${{escHtml(item.stage_bucket)}}" data-track-detail="map"><strong>Ön Özeti Aç →</strong></a>`);
      if (item.portal_url) links.push(`<a href="${{item.portal_url}}" target="_blank" rel="noopener" data-track-event="portal_clicked" data-track-page="index" data-track-fid="${{escHtml(item.fid)}}" data-track-prov="${{escHtml(item.province)}}" data-track-stage="${{escHtml(item.stage_bucket)}}" data-track-detail="map">e-ÇED ↗</a>`);
      const locNote = isExact ? 'Kesin PDF koordinatı' : 'Yaklaşık il merkezi';
      marker.bindPopup(
        `<strong>${{escHtml(item.province)}} / ${{escHtml(item.district)}}</strong><br/>` +
        `${{escHtml(item.title)}}<br/>` +
        `<span style="color:var(--muted)">${{escHtml(item.stage)}} · ${{escHtml(item.annex)}} · ${{escHtml(item.date)}} · ${{locNote}}</span><br/>` +
        links.join(' · ')
      );
      marker.on('popupopen', () => {{
        window.__ecedTrack('map_interacted', {{
          page: 'index',
          filing_id: item.fid || '',
          province: item.province || '',
          stage: item.stage_bucket || '',
          detail: 'marker_popup'
        }});
      }});
      marker.addTo(layerGroup);
      markerByIdx.set(item.idx, marker);
      bounds.push([item.lat, item.lon]);
    }}
    if (prov.value && bounds.length > 0) {{
      map.fitBounds(bounds, {{ maxZoom: 10, padding: [30, 30] }});
    }} else if (!prov.value && !q.value.trim()) {{
      map.setView([39.0, 35.2], 6);
    }}
  }}

  function apply(resetPaging = false) {{
    if (resetPaging) pageLimit = PAGE_SIZE;
    const term = q.value.trim().toLowerCase();
    const selectedProv = prov.value;
    const selectedStage = stageSel.value;
    const matchedCards = [];
    const matchedSet = new Set();

    for (const c of cards) {{
      let ok = true;
      if (mode === 'active') ok = c.dataset.active === '1';
      else if (mode === 'digest') ok = c.dataset.digest === '1';
      else if (mode === 'ek1') ok = c.dataset.annex === 'Ek-1';
      else if (mode === 'rev') ok = c.dataset.rev === '1';
      if (ok && selectedProv) ok = c.dataset.province === selectedProv;
      if (ok && selectedStage) ok = c.dataset.stage === selectedStage;
      if (ok && term) ok = c.dataset.search.includes(term);
      if (ok) {{
        matchedCards.push(c);
        matchedSet.add(Number(c.dataset.idx));
      }}
      c.style.display = 'none';
    }}

    const shownNow = Math.min(matchedCards.length, pageLimit);
    for (let i = 0; i < shownNow; i++) {{
      matchedCards[i].style.display = '';
    }}

    const anyFilter = mode !== 'all' || Boolean(selectedProv) || Boolean(selectedStage) || Boolean(term);
    resetBtn.style.display = anyFilter ? '' : 'none';
    countEl.textContent = `${{matchedCards.length}} eşleşen duyuru (toplam ${{cards.length}})`;
    pageInfoEl.textContent = matchedCards.length > shownNow ? `${{shownNow}} / ${{matchedCards.length}} gösteriliyor` : '';
    if (matchedCards.length > shownNow) {{
      pagerEl.style.display = 'flex';
      const remaining = matchedCards.length - shownNow;
      loadMoreBtn.textContent = `${{Math.min(PAGE_SIZE, remaining)}} duyuru daha göster`;
    }} else {{
      pagerEl.style.display = 'none';
    }}
    syncUrl();
    renderMap(matchedSet);
    return matchedCards.length;
  }}

  let searchTimer = null;
  function bucketCount(n) {{
    if (n <= 0) return '0';
    if (n <= 5) return '1-5';
    if (n <= 20) return '6-20';
    return '20+';
  }}

  function trackFilter(detail, matched) {{
    window.__ecedTrack('filter_applied', {{
      page: 'index',
      province: prov.value || '',
      stage: stageSel.value || mode,
      detail: detail,
      value: matched
    }});
  }}

  cardsContainer.addEventListener('click', (ev) => {{
    const mapBtn = ev.target && ev.target.closest ? ev.target.closest('[data-focus-map]') : null;
    if (mapBtn && map) {{
      const idx = Number(mapBtn.dataset.focusMap);
      const item = mapItemByIdx.get(idx);
      const marker = markerByIdx.get(idx);
      if (item) {{
        if (mapBox.classList.contains('collapsed')) {{
          mapBox.classList.remove('collapsed');
          mapToggle.textContent = 'Haritayı Gizle';
          mapToggle.setAttribute('aria-expanded', 'true');
          try {{ localStorage.setItem('eced_map_hidden', '0'); }} catch {{}}
          map.invalidateSize();
        }}
        mapBox.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
        map.setView([item.lat, item.lon], item.precision === 'exact_pdf' ? 12 : 8);
        if (marker) marker.openPopup();
        window.__ecedTrack('map_interacted', {{
          page: 'index',
          filing_id: item.fid || '',
          province: item.province || '',
          stage: item.stage_bucket || '',
          detail: 'row_focus'
        }});
      }}
      return;
    }}
    const link = ev.target && ev.target.closest ? ev.target.closest('[data-card-action]') : null;
    if (!link) return;
    const card = link.closest('article');
    if (!card) return;
    const act = link.dataset.cardAction;
    const evMap = {{
      digest: 'digest_opened',
      pdf: 'official_pdf_clicked',
      portal: 'portal_clicked',
      md: 'markdown_downloaded'
    }};
    const evName = evMap[act];
    if (!evName) return;
    window.__ecedTrack(evName, {{
      page: 'index',
      filing_id: card.dataset.fid || '',
      province: card.dataset.province || '',
      stage: card.dataset.stage || '',
      detail: 'card'
    }});
  }});

  loadMoreBtn.addEventListener('click', () => {{
    pageLimit += PAGE_SIZE;
    apply(false);
  }});
  showAllBtn.addEventListener('click', () => {{
    pageLimit = cards.length;
    apply(false);
  }});
  shareBtn.addEventListener('click', async () => {{
    try {{
      await navigator.clipboard.writeText(window.location.href);
      shareBtn.textContent = 'Kopyalandı';
      if (shareStatus) shareStatus.textContent = 'Filtre bağlantısı panoya kopyalandı.';
      window.__ecedTrack('copy_action', {{
        page: 'index',
        province: prov.value || '',
        stage: stageSel.value || mode,
        detail: 'share_filter_url'
      }});
      setTimeout(() => (shareBtn.textContent = 'Bağlantıyı Kopyala'), 2000);
    }} catch (e) {{
      shareBtn.textContent = 'Kopyalanamadı';
      if (shareStatus) shareStatus.textContent = 'Bağlantı kopyalanamadı.';
    }}
  }});
  pills.forEach(p => p.addEventListener('click', () => {{
    setModeUi(p.dataset.filter);
    const n = apply(true);
    trackFilter(`pill:${{mode}}`, n);
  }}));
  resetBtn.addEventListener('click', () => {{
    q.value = '';
    prov.value = '';
    stageSel.value = '';
    setModeUi('all');
    apply(true);
  }});
  q.addEventListener('input', () => {{
    const n = apply(true);
    clearTimeout(searchTimer);
    if (q.value.trim().length >= 2) {{
      searchTimer = setTimeout(() => {{
        window.__ecedTrack('search_used', {{
          page: 'index',
          province: prov.value || '',
          stage: stageSel.value || mode,
          detail: bucketCount(n),
          value: n
        }});
      }}, 900);
    }}
  }});
  prov.addEventListener('change', () => {{
    const n = apply(true);
    trackFilter('province', n);
  }});
  stageSel.addEventListener('change', () => {{
    const n = apply(true);
    trackFilter('stage', n);
  }});
  sortSel.addEventListener('change', () => {{
    sortCards();
    const n = apply(true);
    trackFilter(`sort:${{sortSel.value}}`, n);
  }});
  sortCards();
  apply(false);
  window.__ecedTrack('page_view', {{
    page: 'index',
    province: prov.value || '',
    stage: stageSel.value || (mode !== 'all' ? mode : '')
  }});
}})();
</script>
</body>
</html>
"""
    (docs_dir / "index.html").write_text(index_html, encoding="utf-8")
    (docs_dir / "rehber.html").write_text(render_guide_html(site_url=site_url), encoding="utf-8")
    rss_xml = build_rss(shown_filings, digests_index, site_url)
    (docs_dir / "feed.xml").write_text(rss_xml, encoding="utf-8")

    return {
        "total": total,
        "provinces": len(provinces_present),
        "active": active_count,
        "digests_rendered": len(digests_index),
        "exact_geo": exact_geo_count,
        "audit_alerts": rev_alert_cards,
        "gis_verified": len(gis_by_fid),
        "gis_high_alerts": sum(1 for al in gis_alerts_by_fid.values() if any(a.get("severity") == "high" for a in al)),
        "revision_summary": rev_index["summary"],
        "index_path": str(docs_dir / "index.html"),
        "feed_path": str(docs_dir / "feed.xml"),
    }
