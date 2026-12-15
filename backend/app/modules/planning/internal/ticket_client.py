import math
from datetime import date
import httpx

from modules.planning.contracts import TransportType

# Координаты основных транспортных хабов РФ для расчёта тарифов в mock-режиме
HUB_COORDINATES: dict[str, tuple[float, float]] = {
    "MOW": (55.7558, 37.6173),  # Москва
    "LED": (59.9343, 30.3351),  # Санкт-Петербург
    "SVX": (56.8389, 60.6057),  # Екатеринбург
    "KZN": (55.7961, 49.1064),  # Казань
    "OVB": (55.0084, 82.9357),  # Новосибирск
    "AER": (43.5855, 39.7231),  # Сочи
    "KGD": (54.7104, 20.4522),  # Калининград
    "RGK": (51.9581, 85.9603),  # Горно-Алтайск
    "IKT": (52.2869, 104.3050), # Иркутск
    "UUD": (51.8348, 107.5845), # Улан-Удэ
    "MRV": (44.2103, 43.1353),  # Минеральные Воды
    "PES": (61.7849, 34.3469),  # Петрозаводск
    "MMK": (68.9707, 33.0749),  # Мурманск
    "VVO": (43.1155, 131.8855), # Владивосток
    "PKC": (53.0245, 158.6433), # Петропавловск-Камчатский
}

# Эксклавы и островные направления, недоступные без перелёта/парома в базовом наземном режиме
NO_GROUND_ACCESS_CODES = {"KGD", "PKC", "UUS"}


class HybridTicketClient:
    def __init__(
        self,
        mode: str = "mock",
        api_key: str = "",
        base_url: str = "",
        timeout_sec: float = 6.0,
    ) -> None:
        self._mode = mode.lower()
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_sec

    async def get_roundtrip_price(
        self,
        origin_code: str,
        dest_code: str,
        date_start: date,
        date_end: date,
        transport: TransportType,
    ) -> int | None:
        origin = origin_code.upper()
        dest = dest_code.upper()

        if origin == dest:
            return 0

        if self._mode == "live" and self._base_url:
            live_price = await self._fetch_live_price(origin, dest, date_start, date_end, transport)
            if live_price is not None:
                return live_price

        return self._estimate_mock_price(origin, dest, date_start, transport)

    async def _fetch_live_price(
        self,
        origin: str,
        dest: str,
        date_start: date,
        date_end: date,
        transport: TransportType,
    ) -> int | None:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        params = {
            "origin": origin,
            "destination": dest,
            "depart_date": date_start.isoformat(),
            "return_date": date_end.isoformat(),
            "transport": transport,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(
                    f"{self._base_url}/v1/prices/roundtrip",
                    params=params,
                    headers=headers,
                )
                response.raise_for_status()
                payload = response.json()
                price = payload.get("min_roundtrip_price")
                return int(price) if price is not None else None
        except Exception:
            return None

    def _estimate_mock_price(
        self,
        origin: str,
        dest: str,
        date_start: date,
        transport: TransportType,
    ) -> int | None:
        if transport in ("train", "bus") and (
            origin in NO_GROUND_ACCESS_CODES or dest in NO_GROUND_ACCESS_CODES
        ):
            return None

        lat1, lon1 = HUB_COORDINATES.get(origin, (55.7558, 37.6173))
        lat2, lon2 = HUB_COORDINATES.get(dest, (55.7558, 37.6173))
        distance_km = self._haversine_km(lat1, lon1, lat2, lon2)

        # Отсекаем нереалистичные поездки на автобусе свыше 1600 км в одну сторону
        if transport == "bus" and distance_km > 1600:
            return None

        rates_per_km = {
            "plane": 5.8,
            "train": 3.9,
            "bus": 2.7,
        }
        base_fees = {
            "plane": 2800,
            "train": 900,
            "bus": 500,
        }

        # Сезонный коэффициент для летних месяцев и новогодних праздников
        season_multiplier = 1.2 if date_start.month in (6, 7, 8, 12, 1) else 1.0
        one_way = (base_fees[transport] + distance_km * rates_per_km[transport]) * season_multiplier
        return int(round(one_way * 2, -2))

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))