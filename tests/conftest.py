"""Shared test fixtures: in-memory SQLite DB, async session, mock bot."""

from __future__ import annotations

import os

# Set required env vars BEFORE importing any project code.
# Use a dummy PostgreSQL URL so the module-level engine in base.py
# doesn't fail (create_async_engine is lazy — no actual connection).
os.environ.setdefault("BOT_TOKEN", "123:FAKE_TEST_TOKEN")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/testdb")
os.environ.setdefault("YOOMONEY_SECRET", "test_secret")
os.environ.setdefault("YOOMONEY_WALLET", "410011111111111")

from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from shared.models.base import Base
from shared.models.user import User


@pytest.fixture()
async def engine():
    eng = create_async_engine("sqlite+aiosqlite://", echo=False)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture()
async def session(engine):
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as sess:
        yield sess
        await sess.rollback()


@pytest.fixture()
def mock_bot():
    """Create a mock Bot that passes isinstance(bot, Bot) check."""
    from aiogram import Bot

    bot = Bot.__new__(Bot)
    bot._session = AsyncMock()
    bot.send_message = AsyncMock()
    bot.send_invoice = AsyncMock()
    return bot


@pytest.fixture()
async def sample_user(session: AsyncSession) -> User:
    """Create a standard test user with balance=100, ip_limit=2."""
    user = User(
        telegram_id=111111,
        username="testuser",
        first_name="Test",
        balance=Decimal("100"),
        ip_limit=2,
        remnawave_username="u1",
        remnawave_uuid="550e8400-e29b-41d4-a716-446655440000",
        short_uuid="abc123",
        referral_percent=Decimal("10"),
    )
    session.add(user)
    await session.flush()
    return user
