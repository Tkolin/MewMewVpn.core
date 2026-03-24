# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

TklVPN — Telegram bot for VPN subscription management with a Telegram MiniApp frontend. Monorepo with shared Python core (`shared/`), Telegram bot (`bot/`), REST API (`api/`), and Vue 3 frontend (`frontend/`). All user-facing text is in Russian.

## Commands

```bash
# Run full stack (bot + PostgreSQL)
docker-compose up

# Run bot directly (requires PostgreSQL and .env configured)
python -m bot.main

# Database migrations (Alembic)
python -m alembic upgrade head
python -m alembic revision --autogenerate -m "description"

# Frontend development
cd frontend && npm run dev       # dev server on port 3000
cd frontend && npm run build     # type-check + production build

# Linting
ruff check bot/ api/ shared/     # Python lint
ruff format --check bot/ api/ shared/  # Python format check
cd frontend && npm run lint      # ESLint (Vue/TS)

# Pre-commit hooks
pre-commit install               # install hooks (one-time)
pre-commit run --all-files       # run manually

# Debug/simulation scripts (require DB access — run inside Docker or with port-forwarded DB)
python -m scripts.simulate_day <user_id>              # simulate 1 billing day
python -m scripts.simulate_day <user_id> --days 5     # simulate 5 days in a row
python -m scripts.simulate_day <user_id> --dry-run    # no DB writes
python -m scripts.simulate_day <user_id> --no-notify  # skip Telegram notifications
python -m scripts.user_status <user_id>               # show user balance, devices, billing logs
```

## Deployment

GitHub Actions (`.github/workflows/ci-cd.yml`): runs ruff (backend) and ESLint + vue-tsc (frontend) on all pushes/PRs to `main`, then auto-deploys on push to `main` via SSH. Alembic migrations run automatically on container startup via Dockerfile CMD.

## Architecture

### Shared — `shared/`

Common code used by both `bot/` and `api/`:

- **config.py** — Pydantic Settings loading from `.env`.
- **models/** — SQLAlchemy ORM: User, Device, Location, Payment, BillingLog, ReferralReward. User→Devices (one-to-many, cascade delete), User→Payments, Device→Location (many-to-one), User self-referencing FK for referrals.
- **services/** — Business logic: Remnawave VPN panel SDK client (`remnawave` PyPI package), daily billing, notifications, payment provider integrations (Stars/Yoomoney/Heleket).

### Bot — `bot/`

Python 3.12 | aiogram 3.x | SQLAlchemy 2.x async (asyncpg) | PostgreSQL 16 | APScheduler

- **handlers/** — Aiogram routers, one per feature (start, devices, connection, balance, payments, admin, cabinet, referral, locations). Registered in `handlers/__init__.py`, included in dispatcher in `main.py`.
- **middlewares/db.py** — Injects `AsyncSession` into handler kwargs.
- **keyboards/** — InlineKeyboard builders.
- **scheduler/** — APScheduler daily billing job.

Key patterns:
- All DB/HTTP operations are async
- Callback routing uses aiogram `CallbackData` factories (e.g., `MenuCB`, `DeviceCB`, `PaymentMethodCB`)
- Handlers receive `session: AsyncSession` via `DbSessionMiddleware`

### Frontend — `frontend/`

Vue 3 | TypeScript | Vite | Tailwind CSS 3 | Pinia | `@telegram-apps/sdk-vue`

Feature-Sliced Design under `frontend/src/`:
- **app/** — Bootstrap, router (routes: `/`, `/install`, `/install/steps`, `/topup`, `/referral`)
- **entities/** — Domain models and API functions (user, payment, referral)
- **features/** — Composables: `useTopUp`, `useDevices`, `useReferral`, `useInstallSteps`
- **pages/** — Route-level components
- **widgets/** — Composite UI blocks (`StatusCard`, `ActionButtons`)
- **shared/** — HTTP client (ky, auth via `Authorization: tma {initData}`), constants, Telegram SDK wrappers, base UI components

Key patterns:
- `@` path alias maps to `src/`
- API responses: `{ success: boolean, data: T }` / `{ success: false, error: string }`
- Tailwind extends colors with `--tg-theme-*` CSS variables (`tg-*` utilities)
- Pinia store for user data (`useUserStore`); feature state in composables

## Environment

All config via `.env` (see `.env.example`). Key groups: Telegram bot token, database URL, Remnawave API URL/token, payment provider keys, billing parameters, referral percent. Docker Compose overrides `DATABASE_URL` to point to the `db` service. Remnawave panel is deployed separately in `/opt/remnawave/` and connected via external Docker network `remnawave-network`.

### Scripts — `scripts/`

Утилиты для отладки и тестирования биллинга. Требуют доступ к PostgreSQL (запускать внутри Docker или с проброшенной БД).

- **simulate_day.py** — прогоняет полный биллинг-цикл для одного юзера: pending removals → списание → обновление expire в Remnawave → нотификации. Поддерживает `--days N` (несколько дней подряд), `--dry-run`, `--no-notify`.
- **user_status.py** — показывает баланс, Remnawave-статус, устройства, days_left и последние биллинг-логи.

## Sub-project Documentation

See `bot/CLAUDE.md` and `frontend/CLAUDE.md` for detailed per-component guidance.
