"""FastAPI application — REST API for TklVPN frontend and payment webhooks."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import payments, referral, user, webhooks
from shared.config import settings
from shared.models.base import engine
from shared.services.log_bot import TelegramLogHandler, close_log_bot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logging.getLogger().addHandler(TelegramLogHandler())
logger = logging.getLogger(__name__)

# Bot username cache (resolved on startup)
bot_username: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    global bot_username

    # Create a lightweight Bot instance for sending notifications from webhooks
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    app.state.bot = bot

    # Resolve bot username for referral links
    me = await bot.me()
    bot_username = me.username or ""
    app.state.bot_username = bot_username

    logger.info("API started, bot username: @%s", bot_username)

    yield

    # Shutdown
    await engine.dispose()
    await bot.session.close()
    await close_log_bot()
    logger.info("API stopped")


app = FastAPI(
    title="TklVPN API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers under /api prefix
api_router_prefix = "/api"
app.include_router(user.router, prefix=api_router_prefix)
app.include_router(payments.router, prefix=api_router_prefix)
app.include_router(referral.router, prefix=api_router_prefix)
app.include_router(webhooks.router, prefix=api_router_prefix)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
