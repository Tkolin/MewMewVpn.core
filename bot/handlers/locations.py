from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bot.keyboards.inline import LocationCB, locations_kb
from bot.models.location import Location

router = Router()
logger = logging.getLogger(__name__)


@router.callback_query(LocationCB.filter(lambda c: c.action == "select"))
async def select_location(
    callback: CallbackQuery, callback_data: LocationCB, session: AsyncSession
) -> None:
    loc_stmt = select(Location).where(Location.id == callback_data.location_id)
    loc_result = await session.execute(loc_stmt)
    location = loc_result.scalar_one_or_none()

    if not location:
        await callback.answer("Локация не найдена.", show_alert=True)
        return

    if not location.is_available:
        await callback.answer("Локация временно недоступна.", show_alert=True)
        return

    await callback.message.edit_text(  # type: ignore[union-attr]
        f"{location.flag} {location.name}\n\n"
        f"Сервер: {'✅ Доступен' if location.is_available else '❌ Недоступен'}",
    )
    await callback.answer()
