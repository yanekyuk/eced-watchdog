#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin:${PATH:-}"
UV_BIN="$(command -v uv || echo "${HOME}/.local/bin/uv")"

LOCK_FILE="${XDG_RUNTIME_DIR:-/tmp}/eced-watchdog-daily.lock"
exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  echo "Another eced-watchdog daily refresh is already running; exiting."
  exit 0
fi

git -C "${REPO_DIR}" pull --ff-only

"${UV_BIN}" run --project "${REPO_DIR}" eced-watch \
  --root "${REPO_DIR}" \
  --days 7 \
  --check-revisions \
  --max-digests 5 \
  --enrich-gis \
  --max-gis 15 \
  --drop-pdfs

read -r TOTAL DIGESTS < <(
  "${UV_BIN}" run --project "${REPO_DIR}" python -c '
import json, sys, xml.etree.ElementTree as ET
from pathlib import Path

root = Path(sys.argv[1])
ET.parse(root / "docs" / "feed.xml")
filings = json.loads((root / "data" / "filings.json").read_text(encoding="utf-8")).get("filings", [])
digests = len(list((root / "data" / "digests").glob("*_analysis.json")))
print(len(filings), digests)
' "${REPO_DIR}"
)

if [[ -n "$(git -C "${REPO_DIR}" status --short data/ docs/)" ]]; then
  git -C "${REPO_DIR}" add data/ docs/
  git -C "${REPO_DIR}" commit --no-gpg-sign -m "chore(watch): $(date +%F) update (${TOTAL} filings, ${DIGESTS} digests)"
  git -C "${REPO_DIR}" push
else
  echo "No changes in data/ or docs/ to commit."
fi
