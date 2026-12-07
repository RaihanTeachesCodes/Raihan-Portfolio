#!/usr/bin/env bash
# Put the latest code from GitHub (main) live. Run on the server after pushing:
#   sudo bash /opt/portfolio/deploy/update.sh
# Your content in /var/lib/portfolio is never touched.
set -euo pipefail
APP=/opt/portfolio

echo "== Getting the latest code"
git -C "$APP" fetch origin
git -C "$APP" reset --hard origin/main
git -C "$APP" log --oneline -1

echo "== Installing requirements (can take a minute the first time)"
"$APP/.venv/bin/pip" install --progress-bar on -r "$APP/requirements.txt" | grep -v '^Requirement already satisfied' || true

echo "== Restarting"
systemctl restart portfolio
sleep 3
systemctl is-active --quiet portfolio || { journalctl -u portfolio -n 30 --no-pager; exit 1; }
for p in / /about /projects /blog /contact /admin/login; do
    printf '%s %s\n' "$(curl -s -o /dev/null -w '%{http_code}' -H 'Host: raihanportfolio.my.id' -H 'X-Forwarded-Proto: https' "http://127.0.0.1:8100$p")" "$p"
done
echo "Done."
