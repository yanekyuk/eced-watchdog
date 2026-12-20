#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
chmod +x "${REPO_DIR}/scripts/daily-refresh.sh"
UNIT_DIR="${HOME}/.config/systemd/user"
mkdir -p "${UNIT_DIR}"

cat > "${UNIT_DIR}/eced-watchdog.service" <<EOF
[Unit]
Description=Türkiye e-ÇED Watchdog (daily incremental nationwide poll, digest, GIS & publish)
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
Environment=PYTHONUNBUFFERED=1
Environment=PATH=${HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin
EnvironmentFile=-${REPO_DIR}/.env
WorkingDirectory=${REPO_DIR}
ExecStart=${REPO_DIR}/scripts/daily-refresh.sh
Nice=10
EOF

cat > "${UNIT_DIR}/eced-watchdog.timer" <<EOF
[Unit]
Description=Run Türkiye e-ÇED Watchdog daily

[Timer]
OnCalendar=*-*-* 08:45:00
RandomizedDelaySec=5m
Persistent=true

[Install]
WantedBy=timers.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now eced-watchdog.timer
systemctl --user list-timers eced-watchdog.timer --no-pager
