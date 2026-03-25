from __future__ import annotations

from decimal import Decimal

from shared.config import settings


def stars_to_rub(stars: int) -> Decimal:
    return Decimal(str(stars)) * Decimal(str(settings.stars_to_rub_rate))


def rub_to_stars(rub: int) -> int:
    return max(1, int(rub / settings.stars_to_rub_rate))
