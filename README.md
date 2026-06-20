# JayNet — WiFi ISP Hotspot Portal

A self-hosted web portal for managing **MikroTik hotspot** users and prepaid Wi‑Fi
vouchers, inspired by MIKHMON. Built with **FastAPI + SQLite** and a modern
dashboard UI. It talks to RouterOS directly over the API — no RADIUS server needed.

## Features

- 🔐 Simple admin login (session cookies)
- 📊 Live dashboard: router health (CPU/RAM/uptime), user & session counts, revenue
- 👥 Hotspot user CRUD (add/edit/delete, enable/disable, data usage)
- ▤ View hotspot user profiles (rate limits / shared users)
- ⚡ Active session monitor with one‑click disconnect
- 🎟 Bulk voucher generation with customizable codes (length, charset, prefix, price)
- 🖨 Print‑ready voucher cards
- 💰 Sales & usage reports (by profile, by day)
- 🧪 **Demo mode** — explore the whole app with simulated data, no router required

## Quick start (Windows / PowerShell)

```powershell
# 1. Create a virtual environment (Python 3.10+ recommended)
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python run.py
```

Then open <http://localhost:8080> and log in with **admin / admin**.

> The app starts in **Demo mode** so you can click around immediately. Go to
> **Settings** to enter your MikroTik details, test the connection, then turn
> Demo mode off to manage the real router.

## Connecting your MikroTik (hAP lite)

1. In Winbox/terminal, make sure the API service is enabled:

   ```
   /ip service enable api
   /ip service print
   ```

   (Default API port is `8728`, or `8729` for `api-ssl`.)

2. In JayNet → **Settings**, enter the router IP, your username/password, and port.
3. Click **Test connection**, then **Save**, then turn off **Demo mode**.

## Configuration (optional env vars)

| Variable | Default | Purpose |
| --- | --- | --- |
| `JAYNET_ADMIN_USER` | `admin` | Initial admin username (first run only) |
| `JAYNET_ADMIN_PASS` | `admin` | Initial admin password (first run only) |
| `JAYNET_SECRET_KEY` | auto | Session signing key (auto-persisted to `data/secret.key`) |
| `JAYNET_DATABASE_URL` | sqlite | SQLAlchemy database URL |

## Project layout

```
app/
  main.py            FastAPI app + static serving
  config.py          settings & secret handling
  database.py        SQLAlchemy engine/session
  models.py          ORM models
  schemas.py         Pydantic request models
  security.py        password hashing + session tokens
  deps.py            auth / router-client dependencies
  routeros/          RouterOS client (real MikroTik + mock)
  api/               route modules (auth, dashboard, hotspot, vouchers, reports, settings)
web/                 frontend (HTML/CSS/vanilla JS)
run.py               dev launcher (uvicorn, port 8080)
```

## Notes

- Voucher records are stored locally (SQLite) for printing & reporting; the actual
  hotspot users live on the router.
- This is an admin front-end, not a RADIUS/AAA replacement.
- Change the default admin password under **Settings** before exposing it.
