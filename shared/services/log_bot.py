"""Telegram log bot — sends critical errors and purchase notifications to a dedicated chat."""

from __future__ import annotations

import logging
import traceback
from decimal import Decimal

from shared.config import settings

logger = logging.getLogger(__name__)

# Lazy-initialized bot instance
_bot = None


def _get_bot():
    global _bot
    if _bot is None and settings.log_bot_token:
        from aiogram import Bot

        _bot = Bot(token=settings.log_bot_token)
    return _bot


async def _send(text: str) -> None:
    """Send message to log chat. Silently ignores errors to avoid cascading failures."""
    bot = _get_bot()
    if not bot or not settings.log_chat_id:
        return
    try:
        await bot.send_message(settings.log_chat_id, text, parse_mode="HTML")
    except Exception:
        logger.debug("Failed to send log bot message", exc_info=True)


# ── Purchase / Payment logs ──


async def log_payment(
    *,
    user_id: int,
    telegram_id: int,
    username: str | None,
    amount: Decimal,
    provider: str,
    payment_id: int,
) -> None:
    provider_emoji = {"stars": "\u2b50", "yookassa": "\U0001f4b3", "heleket": "\U0001fa99"}.get(provider, "\U0001f4b0")
    name = f"@{username}" if username else f"id:{telegram_id}"
    await _send(
        f"{provider_emoji} <b>Оплата</b>\n"
        f"Пользователь: {name}\n"
        f"Сумма: {amount}\u20bd\n"
        f"Провайдер: {provider}\n"
        f"Payment #{payment_id} | User #{user_id}"
    )


# ── Billing logs ──


async def log_billing_summary(
    *,
    charged: int,
    insufficient: int,
    errors: int,
    total_amount: Decimal,
) -> None:
    status = "\u2705" if errors == 0 else "\u26a0\ufe0f"
    await _send(
        f"{status} <b>Биллинг завершён</b>\n"
        f"Списано: {charged} юзеров на {total_amount}\u20bd\n"
        f"Нехватка баланса: {insufficient}\n"
        f"Ошибки: {errors}"
    )


async def log_billing_error(user_id: int, error: Exception) -> None:
    tb = traceback.format_exception(type(error), error, error.__traceback__)
    short_tb = "".join(tb[-3:])[:500]
    await _send(f"\U0001f534 <b>Ошибка биллинга</b>\nUser #{user_id}\n<pre>{short_tb}</pre>")


# ── Critical error log ──


async def log_critical(source: str, error: Exception, extra: str = "") -> None:
    tb = traceback.format_exception(type(error), error, error.__traceback__)
    short_tb = "".join(tb[-3:])[:500]
    text = f"\U0001f6a8 <b>CRITICAL</b> [{source}]\n<pre>{short_tb}</pre>"
    if extra:
        text += f"\n{extra}"
    await _send(text)


# ── Logging handler for automatic critical error forwarding ──


class TelegramLogHandler(logging.Handler):
    """Python logging handler that forwards ERROR+ logs to the log bot chat."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)

    def emit(self, record: logging.LogRecord) -> None:
        if not settings.log_bot_token or not settings.log_chat_id:
            return
        try:
            import asyncio

            text = f"\U0001f6a8 <b>{record.levelname}</b> [{record.name}]\n<pre>{self.format(record)[:800]}</pre>"

            try:
                loop = asyncio.get_running_loop()
                loop.create_task(_send(text))
            except RuntimeError:
                pass
        except Exception:
            pass


async def close_log_bot() -> None:
    """Close log bot session on shutdown."""
    global _bot
    if _bot is not None:
        await _bot.session.close()
        _bot = None
