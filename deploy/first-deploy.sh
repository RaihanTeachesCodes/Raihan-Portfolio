#!/usr/bin/env bash
# One-time switch of the server to the admin-panel version. Run as root on the server AFTER pushing to GitHub:
#   sudo bash /opt/portfolio/deploy/first-deploy.sh      (or from wherever this repo is checked out)
# Safe to run again. Afterwards, normal deploys are just: push to main (GitHub Action) or `git pull` + restart.
set -euo pipefail

APP=/opt/portfolio
BACKUP=/root/backups/portfolio-before-admin-$(date +%Y%m%d-%H%M%S)

echo "== Backing up current config and code to $BACKUP"
mkdir -p "$BACKUP"
cp /etc/nginx/sites-available/portfolio "$BACKUP/nginx-portfolio"
cp /etc/systemd/system/portfolio.service "$BACKUP/portfolio.service"
tar czf "$BACKUP/opt-portfolio.tgz" --exclude=.venv -C /opt portfolio

echo "== Getting the latest code from GitHub (main branch)"
git -C "$APP" fetch origin
git -C "$APP" reset --hard origin/main
"$APP/.venv/bin/pip" install --progress-bar on -r "$APP/requirements.txt" | grep -v "^Requirement already satisfied" || true

echo "== Installing the service file (content stored in /var/lib/portfolio)"
cp "$APP/deploy/portfolio.service" /etc/systemd/system/portfolio.service
systemctl daemon-reload
systemctl restart portfolio
sleep 3
systemctl is-active --quiet portfolio || { journalctl -u portfolio -n 30 --no-pager; exit 1; }

echo "== Installing the nginx config"
cp "$APP/deploy/nginx-portfolio.conf" /etc/nginx/sites-available/portfolio
if ! nginx -t; then
    echo "nginx config test failed; putting the old one back"
    cp "$BACKUP/nginx-portfolio" /etc/nginx/sites-available/portfolio
    exit 1
fi
systemctl reload nginx

echo "== Checking the site"
for p in / /about /projects /blog /contact /cv /admin/login; do
    printf '%s %s\n' "$(curl -s -o /dev/null -w '%{http_code}' -H 'Host: raihanportfolio.my.id' -H 'X-Forwarded-Proto: https' "http://127.0.0.1:8100$p")" "$p"
done

echo
echo "== Now choose your admin password:"
cd "$APP"
sudo -u www-data PORTFOLIO_DATA_DIR=/var/lib/portfolio "$APP/.venv/bin/flask" --app main admin set-password
echo
echo "Done. Log in at https://raihanportfolio.my.id/admin"
