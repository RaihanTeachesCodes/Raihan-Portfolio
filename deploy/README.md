# Running the portfolio

The site is a small Flask app. Pages are rendered from content stored in SQLite, and everything is edited at **/admin**.

| What | Where |
|---|---|
| Code | `/opt/portfolio` (this repo) |
| Content: database, uploaded images, CV | `/var/lib/portfolio` (never touched by deploys; back this up) |
| App service | `portfolio.service` → gunicorn on `127.0.0.1:8100` |
| Web server | nginx site `portfolio` (see `nginx-portfolio.conf`) |

On first start the app fills the database with the content the static site used to have.

## Deploying

- **First time with the admin:** push to `main`, then run `sudo bash /opt/portfolio/deploy/first-deploy.sh` on the server.
- **After that:** push to `main`, then run `sudo bash /opt/portfolio/deploy/update.sh` on the server. (Or let the GitHub Action do it: it (`.github/workflows/main.yml`) pulls, installs requirements and restarts the app.
  its `SSH_HOST` secret must point at this server.)

## Admin password

Change it in the admin under **Password**. If you're locked out, set a new one on the server:

```bash
cd /opt/portfolio && sudo -u www-data PORTFOLIO_DATA_DIR=/var/lib/portfolio .venv/bin/flask --app main admin set-password
```

## Running on your own computer

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python main.py          # http://127.0.0.1:5000, content goes in ./instance
.venv/bin/flask --app main admin set-password
```

## Backups

Everything you edit is in `/var/lib/portfolio`. Copy that folder to keep a backup, e.g.

```bash
sudo tar czf ~/portfolio-content-$(date +%F).tgz -C /var/lib portfolio
```
