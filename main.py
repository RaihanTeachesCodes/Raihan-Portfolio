"""Raihan's portfolio: public site + admin at /admin.

Run locally:   PORTFOLIO_INSECURE_COOKIES=1 python main.py   (content is stored in ./instance)
Production:    gunicorn main:app, with PORTFOLIO_DATA_DIR=/var/lib/portfolio
"""
import os

from portfolio import create_app

if __name__ == "__main__":
    os.environ.setdefault("PORTFOLIO_INSECURE_COOKIES", "1")  # plain http on localhost

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)
