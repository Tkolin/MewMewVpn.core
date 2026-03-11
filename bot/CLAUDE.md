# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

TklVPN is a Telegram bot for VPN subscription management. Monorepo with shared core (`shared/`), Telegram bot (`bot/`), REST API (`api/`), and Vue 3 frontend (`frontend/`).

## Commands

```bash
# Run with Docker (bot + PostgreSQL)
docker-compose up

# Run bot directly
python -m bot.main

# Database migrations
python -m alembic upgrade head          # apply all
python -m alembic revision --autogenerate -m "description"  # create new

# Frontend
cd frontend && npm run dev              # development
cd frontend && npm run build            # production build

# Deploy (via GitHub Actions on push to main)
# SSH to production server at /opt/vpn-bot

# Linting (ruff)
ruff check bot/ api/ shared/     # lint
ruff format --check bot/ api/ shared/  # format check
ruff check --fix bot/ api/ shared/     # auto-fix
ruff format bot/ api/ shared/          # auto-format
```

## Architecture

**Bot module (Python 3.12, aiogram 3.x)**

```
main.py                    → Bot startup, dispatcher, scheduler init
handlers/                  → Aiogram routers (one per feature)
  ├── start.py             → Registration, referral deep links
  ├── devices.py           → VPN device CRUD
  ├── connection.py        → Config display, QR codes
  ├── balance.py           → Balance display, top-up flow
  ├── payments.py          → Payment processing (Stars/Yoomoney/Heleket)
  ├── admin.py             → Admin panel, broadcasts, user mgmt
  ├── cabinet.py           → User profile
  ├── referral.py          → Referral stats
  └── locations.py         → Server location selection
middlewares/db.py          → Injects AsyncSession into handler kwargs
keyboards/                 → InlineKeyboard builders
scheduler/                 → APScheduler daily billing job
utils/                     → QR code generation
```

**Shared module (`shared/`) — config, models, services used by both bot and api**

```
config.py                  → Pydantic Settings (.env)
models/                    → SQLAlchemy ORM (User, Device, Location, Payment, BillingLog, ReferralReward)
services/
  ├── marzban.py           → Marzban VPN panel API client (httpx)
  ├── billing.py           → Daily per-device billing logic
  ├── notifications.py     → Low balance / VPN status alerts
  └── payment_*.py         → Payment provider integrations
```

**Key patterns:**
- All DB/HTTP operations are async (`asyncpg`, `httpx`)
- Handlers receive `session: AsyncSession` via `DbSessionMiddleware`
- Callback routing uses aiogram `CallbackData` factories (e.g., `MenuCB`, `DeviceCB`, `PaymentMethodCB`)
- Routers registered in `handlers/__init__.py` and included into the main dispatcher in `main.py`
- Config loaded from `.env` via Pydantic Settings; see `.env.example` for all variables
- Imports: use `shared.*` for config/models/services, `bot.*` for bot-specific code

**Frontend (Vue 3, TypeScript, Vite, Tailwind CSS)**

Telegram MiniApp using `@telegram-apps/sdk-vue`. Feature-based structure under `frontend/src/` with Pinia stores and Vue Router.

## Database

7 models with these key relationships:
- User → Devices (one-to-many, cascade delete)
- User → Payments (one-to-many)
- Device → Location (many-to-one)
- User self-referencing FK for referral system

Migrations managed by Alembic (`migrations/`). Auto-run on Docker startup.

## Environment

All config via `.env` file. Key groups: Telegram bot token, database URL, Marzban VPN credentials, payment provider keys, billing parameters, referral percent. See `.env.example`.
