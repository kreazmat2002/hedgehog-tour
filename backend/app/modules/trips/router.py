import json
import math
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.db import get_pool
from app.modules.auth.router import get_current_user

router = APIRouter(prefix="/api/trips", tags=["trips"])

# Локальные фотографии локаций: frontend/public/locations/<location_id>.jpg|jpeg|png|webp
LOCAL_PHOTOS_DIR = Path(__file__).resolve().parents[4] / "frontend" / "public" / "locations"
LOCAL_PHOTO_EXTS = (".jpg", ".jpeg", ".png", ".webp")


def _local_photo_url(location_id) -> Optional[str]:
    if not location_id:
        return None
    loc_id = str(location_id)
    for ext in LOCAL_PHOTO_EXTS:
        candidate = LOCAL_PHOTOS_DIR / f"{loc_id}{ext}"
        if candidate.is_file():
            return f"/locations/{loc_id}{ext}"
    return None

# Координаты городов, которых может не быть в таблице cities (для точки отправления на карте)
CITY_COORDS: Dict[str, Tuple[float, float]] = {
    "славгород": (53.0, 78.645),
    "барнаул": (53.3548, 83.7698),
    "москва": (55.7558, 37.6173),
    "санкт-петербург": (59.9343, 30.3351),
    "спб": (59.9343, 30.3351),
    "новосибирск": (55.0084, 82.9357),
    "томск": (56.4846, 84.9482),
    "кемерово": (55.3547, 86.0873),
    "красноярск": (56.0153, 92.8932),
    "иркутск": (52.287, 104.281),
    "омск": (54.9885, 73.3242),
    "екатеринбург": (56.8389, 60.6057),
    "казань": (55.7963, 49.1064),
    "махачкала": (42.9764, 47.5024),
    "сочи": (43.6028, 39.7342),
}

# Полные адреса городов для точек выезда/возвращения/отелей.
# Геокодер каждый раз получает именно адрес (а не координаты), кэш живёт в сессии браузера.
CITY_ADDRESSES: Dict[str, str] = {
    "славгород": "Алтайский край, город Славгород",
    "барнаул": "Алтайский край, город Барнаул",
    "майма": "Республика Алтай, Майминский район, село Майма",
    "чемал": "Республика Алтай, Чемальский район, село Чемал",
    "акташ": "Республика Алтай, Улаганский район, село Акташ",
    "петрозаводск": "Республика Карелия, город Петрозаводск",
    "сортавала": "Республика Карелия, город Сортавала",
    "дербент": "Республика Дагестан, город Дербент",
    "москва": "Москва",
    "санкт-петербург": "Санкт-Петербург",
    "новосибирск": "Новосибирская область, город Новосибирск",
    "томск": "Томская область, город Томск",
    "кемерово": "Кемеровская область, город Кемерово",
    "красноярск": "Красноярский край, город Красноярск",
    "иркутск": "Иркутская область, город Иркутск",
    "омск": "Омская область, город Омск",
    "екатеринбург": "Свердловская область, город Екатеринбург",
    "казань": "Республика Татарстан, город Казань",
    "махачкала": "Республика Дагестан, город Махачкала",
    "сочи": "Краснодарский край, город Сочи",
}

HOTELS: Dict[str, Tuple[str, float]] = {
    "майма": ("Алтайская долина", 4200.0),
    "чемал": ("Катунь", 3800.0),
    "акташ": ("Чуйский тракт", 3200.0),
    "петрозаводск": ("Онего Палас", 4600.0),
    "сортавала": ("Ладога", 4100.0),
    "дербент": ("Нарын-Кала", 3900.0),
}

TRANSPORT_CANON: Dict[str, str] = {
    "автомобиль": "Автомобиль",
    "авто": "Автомобиль",
    "машина": "Автомобиль",
    "самолёт": "Самолёт",
    "самолет": "Самолёт",
    "поезд": "Поезд",
    "автобус": "Автобус",
}

TRANSPORT_PHRASE: Dict[str, str] = {
    "Автомобиль": "автомобиле",
    "Самолёт": "самолёте",
    "Поезд": "поезде",
    "Автобус": "автобусе",
}


class SearchParamsIn(BaseModel):
    departure_city: str = "Славгород"
    start_date: str
    end_date: str
    budget: float = 0
    transport_type: str = "Автомобиль"
    preferences: Dict[str, List[str]] = Field(default_factory=dict)
    free_text_wishes: str = ""


class BuildTripIn(BaseModel):
    region_id: str
    variant_id: Optional[str] = None
    params: SearchParamsIn


class PreviewReplaceIn(BaseModel):
    region_id: Optional[str] = None
    day_stops: List[dict]
    stop_index: int
    replacement_location_id: str


class SaveTripIn(BaseModel):
    trip_id: Optional[str] = None
    region_id: Optional[str] = None
    title: str
    region_name: str
    departure_city: str
    start_date: str
    end_date: str
    days_count: int
    budget: float
    total_cost: float
    transport_type: str
    preferences: Dict[str, List[str]] = Field(default_factory=dict)
    free_text_wishes: str = ""
    days: List[dict]


def _add_minutes(hhmm: str, minutes: int) -> str:
    try:
        h, m = map(int, str(hhmm).split(":"))
    except (ValueError, AttributeError):
        h, m = 9, 0
    total = (h * 60 + m + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def _fmt_time(minutes_from_midnight: int) -> str:
    total = int(minutes_from_midnight) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def _fmt_duration(minutes: int) -> str:
    minutes = max(0, int(round(minutes)))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours} ч {mins} мин"
    if hours:
        return f"{hours} ч"
    return f"{mins} мин"


def _load_json(value) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def _norm_city(name: str) -> str:
    return (name or "").strip().lower().replace("г.", "").replace("город ", "").strip()


def _normalize_transport(name: Optional[str], fallback: str = "Автомобиль") -> str:
    raw = (name or "").strip()
    if not raw or raw.lower() in ("не важно", "неважно", "любой"):
        raw = (fallback or "Автомобиль").strip()
    return TRANSPORT_CANON.get(raw.lower(), TRANSPORT_CANON.get((fallback or "").lower(), "Автомобиль"))


def _stop_kind(title: str) -> str:
    t = (title or "").strip().lower()
    if t.startswith("выезд из города") or t.startswith("выезд из"):
        return "departure"
    if t.startswith("возвращение в город") or t.startswith("возвращение"):
        return "return"
    if t.startswith("переезд") or t.startswith("трансфер"):
        return "transfer"
    if t.startswith("заселение") or t.startswith("размещение") or t.startswith("проживание"):
        return "hotel"
    return "location"


CITY_DISPLAY: Dict[str, str] = {
    "славгород": "Славгород",
    "барнаул": "Барнаул",
    "майма": "Майма",
    "чемал": "Чемал",
    "акташ": "Акташ",
    "петрозаводск": "Петрозаводск",
    "сортавала": "Сортавала",
    "дербент": "Дербент",
    "москва": "Москва",
    "санкт-петербург": "Санкт-Петербург",
    "новосибирск": "Новосибирск",
    "томск": "Томск",
    "кемерово": "Кемерово",
    "красноярск": "Красноярск",
    "иркутск": "Иркутск",
    "омск": "Омск",
    "екатеринбург": "Екатеринбург",
    "казань": "Казань",
    "махачкала": "Махачкала",
    "сочи": "Сочи",
}
_ADDRESS_TO_CITY: Dict[str, str] = {
    v.strip().lower(): CITY_DISPLAY.get(k, v) for k, v in CITY_ADDRESSES.items()
}


def _city_address(city_name: str) -> str:
    key = _norm_city(city_name)
    if not key:
        return city_name or ""
    return CITY_ADDRESSES.get(key, (city_name or "").strip())


def _city_from_title_or_address(title: str, address: str) -> str:
    t = (title or "").strip()
    low = t.lower()
    for prefix in ("выезд из города ", "возвращение в город "):
        if low.startswith(prefix):
            return t[len(prefix):].strip()
    rev = _ADDRESS_TO_CITY.get((address or "").strip().lower())
    if rev:
        return rev
    return ""


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _estimate_transfer(distance_km: float, transport: str, departure: bool = False) -> Tuple[int, int]:
    """Оценка времени и стоимости переезда по расстоянию и виду транспорта."""
    dist = max(0.0, float(distance_km or 0.0))
    if dist < 8:
        return 30, 0
    if transport == "Самолёт":
        duration = round((dist / 750 * 60 + 90) / 15) * 15
        cost = round((2500 + dist * 7.0) / 100) * 100
    elif transport == "Поезд":
        duration = round((dist / 65 * 60 + 30) / 15) * 15
        cost = round((350 + dist * 3.2) / 50) * 50
    elif transport == "Автобус":
        duration = round((dist / 55 * 60) / 15) * 15
        cost = round((200 + dist * 2.6) / 50) * 50
    else:
        duration = round((dist / 70 * 60) / 15) * 15
        cost = round((dist * 8.0) / 50) * 50
    duration = max(30, min(int(duration), 18 * 60))
    cost = max(0, int(cost))
    return duration, cost


async def _city_coords(conn, city_name: str) -> Optional[Tuple[float, float]]:
    key = _norm_city(city_name)
    if not key:
        return None
    try:
        row = await conn.fetchrow(
            "SELECT latitude, longitude FROM cities WHERE LOWER(name) = $1 AND latitude IS NOT NULL AND longitude IS NOT NULL LIMIT 1",
            key,
        )
        if row:
            return float(row["latitude"]), float(row["longitude"])
    except Exception:
        pass
    return CITY_COORDS.get(key)


async def _pick_hotel(conn, city_name: str) -> Tuple[str, float]:
    key = _norm_city(city_name)
    try:
        row = await conn.fetchrow(
            """
            SELECT ao.name, ao.price
            FROM accommodation_options ao
            JOIN locations l ON l.location_id = ao.location_id
            WHERE LOWER(l.city_name) = $1
            ORDER BY ao.rating DESC, ao.price ASC
            LIMIT 1
            """,
            key,
        )
        if row:
            return str(row["name"]), float(row["price"] or 4000)
    except Exception:
        pass
    if key in HOTELS:
        return HOTELS[key]
    city_label = (city_name or "городе").strip()
    return f"Гостиница «{city_label.capitalize()}»", 4000.0


async def _fetch_region(conn, region_id: str):
    try:
        return await conn.fetchrow(
            "SELECT region_id, name, summary, tags, recommended_budget FROM regions WHERE region_id = $1::uuid",
            region_id,
        )
    except Exception:
        return None


async def _fetch_template_variants(conn, region_id: str) -> list:
    try:
        return await conn.fetch(
            """
            SELECT trip_id, region_id, title, region_name, departure_city, transport_name,
                   start_date, end_date, days_count, budget, total_cost, ai_payload
            FROM trips
            WHERE region_id = $1::uuid AND is_template = TRUE
            ORDER BY title ASC
            """,
            region_id,
        )
    except Exception:
        return []


async def _serialize_trip(
    conn,
    trip,
    *,
    include_trip_id: bool,
    params: Optional[SearchParamsIn] = None,
) -> dict:
    ai_payload = _load_json(trip["ai_payload"])
    day_rows = await conn.fetch(
        "SELECT day_id, day_number, day_date, summary FROM trip_days WHERE trip_id = $1::uuid ORDER BY day_number ASC",
        trip["trip_id"],
    )

    start_override = None
    if params is not None:
        try:
            start_override = date.fromisoformat(params.start_date)
        except ValueError:
            start_override = None

    days_out = []
    total_cost = 0.0
    for d in day_rows:
        act_rows = await conn.fetch(
            """
            SELECT a.activity_id, a.location_id, a.custom_title, a.address,
                   a.start_time, a.end_time, a.visit_time_minutes, a.order_index,
                   a.cost, a.is_replaced, a.notes,
                   l.city_name AS location_city,
                   l.description AS location_description,
                   l.address AS location_address,
                   lc.name AS category_name,
                   COALESCE(c.name, l.city_name, '') AS city_name,
                   c.latitude, c.longitude,
                   (
                       SELECT lp.url FROM location_photos lp
                       WHERE lp.location_id = a.location_id
                       ORDER BY lp.is_main DESC, lp.photo_id
                       LIMIT 1
                   ) AS location_photo_url
            FROM day_activities a
            LEFT JOIN locations l ON l.location_id = a.location_id
            LEFT JOIN location_categories lc ON lc.category_id = l.category_id
            LEFT JOIN cities c ON c.city_id = l.city_id
            WHERE a.day_id = $1::uuid
            ORDER BY a.order_index ASC, a.start_time ASC
            """,
            d["day_id"],
        )

        day_date = d["day_date"]
        if start_override is not None:
            day_date = start_override + timedelta(days=int(d["day_number"]) - 1)

        stops = []
        for idx, a in enumerate(act_rows):
            cost = float(a["cost"] or 0)
            total_cost += cost
            title = a["custom_title"] or "Локация"
            kind = _stop_kind(title)
            description = a["location_description"] or a["notes"] or ""
            if kind == "location" and a["notes"] and not a["location_description"]:
                description = a["notes"]
            city_name = a["city_name"] or a["location_city"] or ""
            if not city_name and kind != "location":
                # У выезда/возвращения/отеля адрес — это город, куда прибывает путешественник
                city_name = (
                    _city_from_title_or_address(title, a["address"] or "")
                    or a["address"]
                    or ""
                )
            address_text = a["address"] or ""
            if kind == "location" and a["location_address"]:
                address_text = a["location_address"]
            elif kind in ("departure", "return", "hotel") and city_name:
                address_text = _city_address(city_name)
            photo_url = a["location_photo_url"] or _local_photo_url(a["location_id"])
            stops.append(
                {
                    "stop_id": str(a["activity_id"]),
                    "location_id": str(a["location_id"]) if a["location_id"] else None,
                    "order_index": idx,
                    "start_time": a["start_time"] or "09:00",
                    "end_time": a["end_time"] or _add_minutes(a["start_time"] or "09:00", int(a["visit_time_minutes"] or 0)),
                    "visit_duration_minutes": int(a["visit_time_minutes"] or 0),
                    "visit_cost": cost,
                    "city_name": city_name,
                    "title": title,
                    "address_text": address_text,
                    "description": description,
                    "category_label": a["category_name"] or "",
                    "notes": a["notes"] or "",
                    "is_replaced": bool(a["is_replaced"]),
                    "stop_kind": kind,
                    "latitude": float(a["latitude"]) if a["latitude"] is not None else None,
                    "longitude": float(a["longitude"]) if a["longitude"] is not None else None,
                    "photo_url": photo_url,
                }
            )

        days_out.append(
            {
                "day_number": int(d["day_number"]),
                "day_date": day_date.isoformat(),
                "day_title": d["summary"] or f"День {d['day_number']}",
                "stops": stops,
            }
        )

    if days_out:
        start_date = days_out[0]["day_date"]
        end_date = days_out[-1]["day_date"]
        days_count = len(days_out)
    else:
        start_date = params.start_date if params else trip["start_date"].isoformat()
        end_date = params.end_date if params else trip["end_date"].isoformat()
        days_count = int(trip["days_count"] or 1)

    preferences = ai_payload.get("preferences") if isinstance(ai_payload.get("preferences"), dict) else {}
    free_text = ai_payload.get("free_text_wishes") or ""
    departure_city = trip["departure_city"] or ""
    budget = float(trip["budget"] or 0)
    transport_type = trip["transport_name"] or "Автомобиль"

    if params is not None:
        departure_city = params.departure_city or departure_city
        budget = float(params.budget or 0)
        transport_type = params.transport_type or transport_type
        preferences = params.preferences or {}
        free_text = params.free_text_wishes or ""

    cover_photo_url = next(
        (s["photo_url"] for d in days_out for s in d["stops"] if s.get("photo_url")),
        None,
    )

    return {
        "trip_id": str(trip["trip_id"]) if include_trip_id else None,
        "region_id": str(trip["region_id"]) if trip["region_id"] else None,
        "title": trip["title"],
        "region_name": trip["region_name"] or "",
        "departure_city": departure_city,
        "start_date": start_date,
        "end_date": end_date,
        "days_count": days_count,
        "budget": budget,
        "total_cost": total_cost,
        "transport_type": transport_type,
        "preferences": preferences,
        "free_text_wishes": free_text,
        "is_saved": include_trip_id and not bool(trip["is_template"]) if "is_template" in trip.keys() else include_trip_id,
        "cover_photo_url": cover_photo_url,
        "days": days_out,
    }


def _make_departure_stop(
    dep_city: str,
    dep_coords: Optional[Tuple[float, float]],
    target_city: str,
    target_coords: Optional[Tuple[float, float]],
    transport: str,
    start_min: int,
) -> dict:
    dist = 0.0
    if dep_coords and target_coords:
        dist = _haversine_km(dep_coords[0], dep_coords[1], target_coords[0], target_coords[1])
    duration, cost = _estimate_transfer(dist, transport, departure=True)
    title = f"Выезд из города {dep_city} на {TRANSPORT_PHRASE.get(transport, 'транспорте')}"
    route_note = (
        f" Расстояние до следующего пункта (~{target_city}): ~{int(round(dist))} км."
        if dist >= 8
        else ""
    )
    description = (
        f"Выезд из г. {dep_city} на транспорте «{transport}» в сторону «{target_city}»."
        f"{route_note} Время в пути: {_fmt_duration(duration)}, стоимость: {cost} ₽."
    )
    return {
        "stop_id": f"departure-{start_min}",
        "location_id": None,
        "order_index": 0,
        "start_time": _fmt_time(start_min),
        "end_time": _fmt_time(start_min + duration),
        "visit_duration_minutes": duration,
        "visit_cost": cost,
        "city_name": dep_city,
        "title": title,
        "address_text": _city_address(dep_city),
        "description": description,
        "is_replaced": False,
        "stop_kind": "departure",
        "latitude": dep_coords[0] if dep_coords else None,
        "longitude": dep_coords[1] if dep_coords else None,
        "photo_url": None,
    }


def _make_return_stop(
    dep_city: str,
    dep_coords: Optional[Tuple[float, float]],
    from_city: str,
    from_coords: Optional[Tuple[float, float]],
    transport: str,
    start_min: int,
) -> dict:
    dist = 0.0
    if dep_coords and from_coords:
        dist = _haversine_km(from_coords[0], from_coords[1], dep_coords[0], dep_coords[1])
    duration, cost = _estimate_transfer(dist, transport, departure=False)
    title = f"Возвращение в город {dep_city} на {TRANSPORT_PHRASE.get(transport, 'транспорте')}"
    route_note = f" Расстояние ~{int(round(dist))} км." if dist >= 8 else ""
    description = (
        f"Возвращение в г. {dep_city} из г. {from_city or 'места отдыха'} на транспорте «{transport}»."
        f"{route_note} Время в пути: {_fmt_duration(duration)}, стоимость: {cost} ₽."
    )
    return {
        "stop_id": f"return-{start_min}",
        "location_id": None,
        "order_index": 0,
        "start_time": _fmt_time(start_min),
        "end_time": _fmt_time(start_min + duration),
        "visit_duration_minutes": duration,
        "visit_cost": cost,
        "city_name": dep_city,
        "title": title,
        "address_text": _city_address(dep_city),
        "description": description,
        "is_replaced": False,
        "stop_kind": "return",
        "latitude": dep_coords[0] if dep_coords else None,
        "longitude": dep_coords[1] if dep_coords else None,
        "photo_url": None,
    }


def _make_transfer_stop(
    key: str,
    from_city: str,
    from_coords: Optional[Tuple[float, float]],
    to_city: str,
    to_coords: Optional[Tuple[float, float]],
    target_title: str,
    transport_pref: str,
    start_min: int,
) -> dict:
    dist = 0.0
    if from_coords and to_coords:
        dist = _haversine_km(from_coords[0], from_coords[1], to_coords[0], to_coords[1])
    same_city = _norm_city(from_city) == _norm_city(to_city)
    if same_city or dist < 8:
        duration, cost = 30, 0
        title = f"Трансфер к локации «{target_title}»"
        description = (
            f"Переезд по городу {to_city or from_city} к локации «{target_title}». "
            f"Время в пути: 30 мин, стоимость: 0 ₽."
        )
    else:
        local_transport = (
            transport_pref
            if dist >= 300 or transport_pref in ("Автомобиль", "Автобус")
            else "Автомобиль"
        )
        duration, cost = _estimate_transfer(dist, local_transport, departure=False)
        title = f"Переезд: {from_city} → {to_city} ({local_transport})"
        description = (
            f"Переезд между локациями на транспорте «{local_transport}». "
            f"Расстояние ~{int(round(dist))} км, время в пути: {_fmt_duration(duration)}, "
            f"стоимость: {cost} ₽."
        )
    return {
        "stop_id": f"transfer-{key}",
        "location_id": None,
        "order_index": 0,
        "start_time": _fmt_time(start_min),
        "end_time": _fmt_time(start_min + duration),
        "visit_duration_minutes": duration,
        "visit_cost": cost,
        "city_name": to_city or from_city,
        "title": title,
        "address_text": to_city or from_city,
        "description": description,
        "is_replaced": False,
        "stop_kind": "transfer",
        "latitude": to_coords[0] if to_coords else None,
        "longitude": to_coords[1] if to_coords else None,
        "photo_url": None,
    }


async def _enrich_built_trip(conn, built: dict, effective_transport: str) -> dict:
    """Добавляет в готовый маршрут выезд из города, переезды между локациями и отели."""
    transport = _normalize_transport(effective_transport, "Автомобиль")
    dep_city = (built.get("departure_city") or "").strip()
    dep_coords = await _city_coords(conn, dep_city)
    new_days = []
    prev_city: Optional[str] = None
    prev_coords: Optional[Tuple[float, float]] = None

    for day_idx, day in enumerate(built.get("days", [])):
        location_stops = [
            s for s in day.get("stops", []) if _stop_kind(s.get("title", "")) == "location"
        ]
        for s in location_stops:
            if s.get("latitude") is None or s.get("longitude") is None:
                coords = await _city_coords(conn, s.get("city_name") or "")
                if coords:
                    s["latitude"], s["longitude"] = coords

        new_stops: List[dict] = []
        cur_min = 6 * 60 if day_idx == 0 else 9 * 60
        day_city: Optional[str] = None
        day_coords: Optional[Tuple[float, float]] = None

        if day_idx == 0:
            first = location_stops[0] if location_stops else None
            target_city = (
                (first.get("city_name") if first else None)
                or built.get("region_name")
                or dep_city
                or "Регион"
            )
            if first and first.get("latitude") is not None and first.get("longitude") is not None:
                target_coords: Optional[Tuple[float, float]] = (
                    float(first["latitude"]),
                    float(first["longitude"]),
                )
            else:
                target_coords = await _city_coords(conn, target_city)
            dep_stop = _make_departure_stop(
                dep_city or "город отправления",
                dep_coords,
                target_city,
                target_coords,
                transport,
                cur_min,
            )
            new_stops.append(dep_stop)
            cur_min += dep_stop["visit_duration_minutes"] + 15
            prev_city = dep_city or "город отправления"
            prev_coords = dep_coords
        elif prev_city and location_stops:
            first = location_stops[0]
            to_city = first.get("city_name") or prev_city
            to_coords = (
                (float(first["latitude"]), float(first["longitude"]))
                if first.get("latitude") is not None and first.get("longitude") is not None
                else await _city_coords(conn, to_city)
            )
            transfer = _make_transfer_stop(
                f"{day_idx + 1}-0",
                prev_city,
                prev_coords,
                to_city,
                to_coords,
                first.get("title") or to_city,
                transport,
                cur_min,
            )
            new_stops.append(transfer)
            cur_min += transfer["visit_duration_minutes"] + 15

        for loc_idx, loc in enumerate(location_stops):
            loc_city = loc.get("city_name") or prev_city or ""
            loc_coords = (
                (float(loc["latitude"]), float(loc["longitude"]))
                if loc.get("latitude") is not None and loc.get("longitude") is not None
                else prev_coords
            )
            if loc_idx > 0 and prev_city:
                transfer = _make_transfer_stop(
                    f"{day_idx + 1}-{loc_idx}",
                    prev_city,
                    prev_coords,
                    loc_city,
                    loc_coords,
                    loc.get("title") or loc_city,
                    transport,
                    cur_min,
                )
                new_stops.append(transfer)
                cur_min += transfer["visit_duration_minutes"] + 15

            duration = int(loc.get("visit_duration_minutes") or 60)
            cost = float(loc.get("visit_cost") or 0)
            stop = dict(loc)
            stop["order_index"] = len(new_stops)
            stop["start_time"] = _fmt_time(cur_min)
            stop["end_time"] = _fmt_time(cur_min + duration)
            stop["end_time"] = _add_minutes(stop["start_time"], duration)
            stop["visit_duration_minutes"] = duration
            stop["visit_cost"] = cost
            stop["stop_kind"] = "location"
            stop["latitude"] = loc_coords[0] if loc_coords else loc.get("latitude")
            stop["longitude"] = loc_coords[1] if loc_coords else loc.get("longitude")
            new_stops.append(stop)
            cur_min += duration + 30
            prev_city = loc_city
            prev_coords = loc_coords
            day_city = loc_city
            day_coords = loc_coords

        hotel_city = day_city or prev_city or built.get("region_name") or "город"
        hotel_coords = day_coords or prev_coords or await _city_coords(conn, hotel_city)
        hotel_name, hotel_price = await _pick_hotel(conn, hotel_city)
        if hotel_name.strip().lower().startswith(("отель", "гостиница", "гостевой", "гостиничный", "база")):
            hotel_title = f"Заселение: {hotel_name}"
        else:
            hotel_title = f"Заселение в отель «{hotel_name}»"
        hotel_duration = 60
        hotel_stop = {
            "stop_id": f"hotel-{day_idx + 1}",
            "location_id": None,
            "order_index": len(new_stops),
            "start_time": _fmt_time(cur_min),
            "end_time": _fmt_time(cur_min + hotel_duration),
            "visit_duration_minutes": hotel_duration,
            "visit_cost": float(hotel_price),
            "city_name": hotel_city,
            "title": hotel_title,
            "address_text": _city_address(hotel_city),
            "description": (
                f"Размещение в г. {hotel_city} ({hotel_name}). Стоимость проживания за ночь: "
                f"{int(hotel_price)} ₽."
            ),
            "is_replaced": False,
            "stop_kind": "hotel",
            "latitude": hotel_coords[0] if hotel_coords else None,
            "longitude": hotel_coords[1] if hotel_coords else None,
            "photo_url": None,
        }
        new_stops.append(hotel_stop)
        cur_min += hotel_duration + 30

        # Финальная точка маршрута — возвращение в город отправления.
        if day_idx == len(built.get("days", [])) - 1:
            return_city = dep_city or "город отправления"
            return_coords = dep_coords
            return_stop = _make_return_stop(
                return_city,
                return_coords,
                hotel_city,
                hotel_coords,
                transport,
                cur_min,
            )
            return_stop["order_index"] = len(new_stops)
            new_stops.append(return_stop)

        new_days.append(
            {
                "day_number": day.get("day_number", day_idx + 1),
                "day_date": day.get("day_date"),
                "day_title": day.get("day_title") or f"День {day_idx + 1}",
                "stops": new_stops,
            }
        )

    total_cost = sum(
        float(st.get("visit_cost", 0) or 0) for d in new_days for st in d["stops"]
    )
    cover_photo_url = next(
        (st["photo_url"] for d in new_days for st in d["stops"] if st.get("photo_url")),
        built.get("cover_photo_url"),
    )
    built["days"] = new_days
    built["days_count"] = len(new_days)
    if new_days:
        built["start_date"] = new_days[0]["day_date"]
        built["end_date"] = new_days[-1]["day_date"]
    built["total_cost"] = total_cost
    built["transport_type"] = transport
    built["cover_photo_url"] = cover_photo_url
    return built


async def _build_fallback_trip(conn, region, params: SearchParamsIn) -> dict:
    locs = await conn.fetch(
        """
        SELECT l.location_id, l.name, l.address, l.city_name, l.description,
               l.visit_time_minutes, l.cost, lc.name AS category_name,
               c.latitude, c.longitude
        FROM locations l
        LEFT JOIN location_categories lc ON lc.category_id = l.category_id
        LEFT JOIN cities c ON c.city_id = l.city_id
        WHERE l.region_id = $1::uuid
        ORDER BY l.name ASC
        """,
        region["region_id"],
    )
    loc_rows = [dict(x) for x in locs]
    if not loc_rows:
        raise HTTPException(status_code=404, detail="В регионе пока нет локаций для маршрута")

    try:
        start_d = date.fromisoformat(params.start_date)
        end_d = date.fromisoformat(params.end_date)
        days_count = min(max(1, (end_d - start_d).days + 1), 5)
    except ValueError:
        start_d = date.today()
        days_count = 1

    cities = await conn.fetch(
        "SELECT name FROM cities WHERE region_id = $1::uuid ORDER BY name ASC", region["region_id"]
    )
    city_names = [c["name"] for c in cities] or [region["name"]]

    days_out = []
    total_cost = 0.0
    for d_idx in range(days_count):
        cur_date = start_d + timedelta(days=d_idx)
        cur_time = "09:00"
        stops = []
        for s_idx in range(2):
            loc = loc_rows[(d_idx * 2 + s_idx) % len(loc_rows)]
            dur = int(loc["visit_time_minutes"] or 60)
            cost = float(loc["cost"] or 0)
            total_cost += cost
            stops.append(
                {
                    "stop_id": f"temp-{d_idx}-{s_idx}",
                    "location_id": str(loc["location_id"]),
                    "order_index": s_idx,
                    "start_time": cur_time,
                    "end_time": _add_minutes(cur_time, dur),
                    "visit_duration_minutes": dur,
                    "visit_cost": cost,
                    "city_name": loc["city_name"] or city_names[d_idx % len(city_names)],
                    "title": loc["name"],
                    "address_text": loc["address"] or "",
                    "description": loc["description"] or "",
                    "category_label": loc["category_name"] or "",
                    "is_replaced": False,
                    "stop_kind": "location",
                    "latitude": float(loc["latitude"]) if loc["latitude"] is not None else None,
                    "longitude": float(loc["longitude"]) if loc["longitude"] is not None else None,
                    "photo_url": None,
                }
            )
            cur_time = _add_minutes(cur_time, dur + 30)
        days_out.append(
            {
                "day_number": d_idx + 1,
                "day_date": cur_date.isoformat(),
                "day_title": f"День {d_idx + 1} · {city_names[d_idx % len(city_names)]}",
                "stops": stops,
            }
        )

    return {
        "trip_id": None,
        "region_id": str(region["region_id"]),
        "title": f"Маршрут: {region['name']}",
        "region_name": region["name"],
        "departure_city": params.departure_city,
        "start_date": days_out[0]["day_date"],
        "end_date": days_out[-1]["day_date"],
        "days_count": len(days_out),
        "budget": params.budget,
        "total_cost": total_cost,
        "transport_type": params.transport_type,
        "preferences": params.preferences,
        "free_text_wishes": params.free_text_wishes,
        "is_saved": False,
        "cover_photo_url": None,
        "days": days_out,
    }


@router.post("/regions")
async def list_regions(_params: SearchParamsIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT region_id, name, summary, tags, recommended_budget FROM regions ORDER BY name ASC"
        )
    return [
        {
            "id": str(r["region_id"]),
            "slug": r["name"].lower().replace(" ", "-"),
            "name": r["name"],
            "summary": r["summary"] or "",
            "tags": list(r["tags"] or []),
            "min_budget": float(r["recommended_budget"] or 0),
        }
        for r in rows
    ]


@router.get("/regions/{region_id}/city-variants")
async def list_city_variants(region_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        region = await _fetch_region(conn, region_id)
        if not region:
            raise HTTPException(status_code=404, detail="Регион не найден")

        templates = await _fetch_template_variants(conn, region_id)
        if templates:
            result = []
            for t in templates:
                payload = _load_json(t["ai_payload"])
                cities_sequence = payload.get("cities_sequence") or []
                result.append(
                    {
                        "id": str(t["trip_id"]),
                        "region_id": str(t["region_id"]),
                        "title": t["title"],
                        "cities_sequence": list(cities_sequence),
                        "description": payload.get("summary") or t["title"],
                        "days_count": int(t["days_count"] or 1),
                        "estimated_cost": float(t["total_cost"] or 0),
                    }
                )
            return result

        cities = await conn.fetch(
            "SELECT name FROM cities WHERE region_id = $1::uuid ORDER BY name ASC", region_id
        )
        cost = await conn.fetchval(
            "SELECT COALESCE(SUM(cost), 0) FROM locations WHERE region_id = $1::uuid", region_id
        )
        return [
            {
                "id": "",
                "region_id": region_id,
                "title": f"Маршрут: {region['name']}",
                "cities_sequence": [c["name"] for c in cities],
                "description": region["summary"] or "",
                "days_count": 1,
                "estimated_cost": float(cost or 0),
            }
        ]


@router.post("/build")
async def build_trip(req: BuildTripIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        region = await _fetch_region(conn, req.region_id)
        if not region:
            raise HTTPException(status_code=404, detail="Регион не найден")

        template = None
        if req.variant_id:
            try:
                template = await conn.fetchrow(
                    """
                    SELECT trip_id, region_id, title, region_name, departure_city, transport_name,
                           start_date, end_date, days_count, budget, total_cost, is_template, ai_payload
                    FROM trips
                    WHERE trip_id = $1::uuid AND region_id = $2::uuid AND is_template = TRUE
                    """,
                    req.variant_id,
                    req.region_id,
                )
            except Exception:
                template = None
            if not template:
                raise HTTPException(status_code=404, detail="Вариант маршрута не найден")

        if template is None:
            templates = await _fetch_template_variants(conn, req.region_id)
            template = templates[0] if templates else None

        if template is None:
            built = await _build_fallback_trip(conn, region, req.params)
            effective = _normalize_transport(req.params.transport_type, "Автомобиль")
            built["transport_type"] = effective
            return await _enrich_built_trip(conn, built, effective)

        if "is_template" not in template.keys():
            template = await conn.fetchrow(
                """
                SELECT trip_id, region_id, title, region_name, departure_city, transport_name,
                       start_date, end_date, days_count, budget, total_cost, is_template, ai_payload
                FROM trips WHERE trip_id = $1::uuid
                """,
                template["trip_id"],
            )

        built = await _serialize_trip(conn, template, include_trip_id=False, params=req.params)
        built["region_id"] = str(region["region_id"])
        built["title"] = template["title"]
        effective = _normalize_transport(req.params.transport_type, template["transport_name"] or "Автомобиль")
        built["transport_type"] = effective
        return await _enrich_built_trip(conn, built, effective)


@router.get("/locations/{location_id}")
async def get_location_details(location_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            loc = await conn.fetchrow(
                """
                SELECT l.*, COALESCE(lc.name, '') AS category_name
                FROM locations l
                LEFT JOIN location_categories lc ON lc.category_id = l.category_id
                WHERE l.location_id = $1::uuid
                """,
                location_id,
            )
        except Exception:
            loc = None
        if not loc:
            raise HTTPException(status_code=404, detail="Локация не найдена")

        reviews = await conn.fetch(
            "SELECT review_id, author_name, review_text, created_at FROM location_reviews WHERE location_id = $1::uuid ORDER BY created_at DESC",
            location_id,
        )
        features = await conn.fetch(
            "SELECT name, value FROM location_features WHERE location_id = $1::uuid",
            location_id,
        )
        photos = await conn.fetch(
            "SELECT url, is_main FROM location_photos WHERE location_id = $1::uuid ORDER BY is_main DESC, photo_id",
            location_id,
        )
        alternatives = await conn.fetch(
            """
            SELECT l.location_id, l.city_name, l.name AS title,
                   COALESCE(lc.name, '') AS category_label, l.address AS address_text,
                   l.visit_time_minutes AS visit_duration_minutes, l.cost AS visit_cost
            FROM locations l
            LEFT JOIN location_categories lc ON lc.category_id = l.category_id
            WHERE l.region_id = $1 AND l.location_id <> $2::uuid
            ORDER BY l.rating DESC
            LIMIT 5
            """,
            loc["region_id"],
            location_id,
        )

    return {
        "location_id": str(loc["location_id"]),
        "region_id": str(loc["region_id"]) if loc["region_id"] else None,
        "city_name": loc["city_name"] or "",
        "title": loc["name"],
        "category_label": loc["category_name"] or "",
        "address_text": loc["address"] or "",
        "description": loc["description"] or "",
        "visit_duration_minutes": int(loc["visit_time_minutes"] or 0),
        "visit_cost": float(loc["cost"] or 0),
        "rating": float(loc["rating"] or 0),
        "photo_url": (photos[0]["url"] if photos else None) or _local_photo_url(loc["location_id"]),
        "photos": [p["url"] for p in photos] or ([_local_photo_url(loc["location_id"])] if _local_photo_url(loc["location_id"]) else []),
        "reviews": [
            {
                "review_id": str(r["review_id"]),
                "author_name": r["author_name"],
                "comment_text": r["review_text"],
                "review_date": r["created_at"],
            }
            for r in reviews
        ],
        "features": [
            f"{f['name']}: {f['value']}" if f["name"] and f["name"] != "Совет" else f["value"]
            for f in features
        ],
        "alternatives": [
            {
                "location_id": str(a["location_id"]),
                "city_name": a["city_name"] or "",
                "title": a["title"],
                "category_label": a["category_label"] or "",
                "address_text": a["address_text"] or "",
                "visit_duration_minutes": int(a["visit_duration_minutes"] or 0),
                "visit_cost": float(a["visit_cost"] or 0),
            }
            for a in alternatives
        ],
    }


@router.post("/day/preview-changes")
async def preview_day_changes(req: PreviewReplaceIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            new_loc = await conn.fetchrow(
                """
                SELECT l.location_id, l.city_name, l.name AS title, l.address AS address_text,
                       l.description, l.visit_time_minutes AS visit_duration_minutes, l.cost AS visit_cost
                FROM locations l
                WHERE l.location_id = $1::uuid
                """,
                req.replacement_location_id,
            )
        except Exception:
            new_loc = None
    if not new_loc:
        raise HTTPException(status_code=404, detail="Выбранная локация не найдена в БД")

    updated = [dict(s) for s in req.day_stops]
    if req.stop_index < 0 or req.stop_index >= len(updated):
        raise HTTPException(status_code=400, detail="Некорректный индекс активности")

    cur_time = updated[0].get("start_time") or "09:00"
    for idx, stop in enumerate(updated):
        stop["start_time"] = cur_time
        stop["order_index"] = idx
        if idx == req.stop_index:
            stop["location_id"] = str(new_loc["location_id"])
            stop["city_name"] = new_loc["city_name"] or ""
            stop["title"] = new_loc["title"]
            stop["address_text"] = new_loc["address_text"] or ""
            stop["description"] = new_loc["description"] or ""
            stop["stop_kind"] = "location"
            stop["visit_duration_minutes"] = int(new_loc["visit_duration_minutes"] or 0)
            stop["visit_cost"] = float(new_loc["visit_cost"] or 0)
            stop["is_replaced"] = True
        cur_time = _add_minutes(cur_time, int(stop.get("visit_duration_minutes", 90)) + 30)
        stop["end_time"] = _add_minutes(stop["start_time"], int(stop.get("visit_duration_minutes", 90)))

    day_total_cost = sum(float(s.get("visit_cost", 0)) for s in updated)
    day_total_minutes = sum(int(s.get("visit_duration_minutes", 0)) for s in updated)

    return {
        "preview_stops": updated,
        "day_total_cost": day_total_cost,
        "day_total_minutes": day_total_minutes,
    }


async def _resolve_region_id(conn, req: SaveTripIn) -> Optional[str]:
    if req.region_id:
        found = await conn.fetchval(
            "SELECT region_id FROM regions WHERE region_id::text = $1 LIMIT 1", req.region_id
        )
        if found:
            return str(found)
    found = await conn.fetchval("SELECT region_id FROM regions WHERE name = $1 LIMIT 1", req.region_name)
    return str(found) if found else None


async def _resolve_transport_id(conn, transport_type: str) -> Optional[str]:
    found = await conn.fetchval(
        "SELECT transport_id FROM transport_types WHERE LOWER(name) = LOWER($1) LIMIT 1",
        transport_type or "Автомобиль",
    )
    if not found:
        found = await conn.fetchval(
            "SELECT transport_id FROM transport_types WHERE code = 'car' LIMIT 1"
        )
    return str(found) if found else None


async def _insert_days_and_activities(conn, trip_id: str, days: List[dict]) -> None:
    for d in days:
        day_id = await conn.fetchval(
            """
            INSERT INTO trip_days (trip_id, day_number, day_date, summary)
            VALUES ($1::uuid, $2, $3::date, $4)
            RETURNING day_id
            """,
            trip_id,
            int(d["day_number"]),
            date.fromisoformat(str(d["day_date"])) if not isinstance(d["day_date"], date) else d["day_date"],
            d.get("day_title") or d.get("summary") or "",
        )
        for idx, st in enumerate(d.get("stops", [])):
            start_time = st.get("start_time") or "09:00"
            duration = int(st.get("visit_duration_minutes", 60) or 0)
            end_time = st.get("end_time") or _add_minutes(start_time, duration)
            location_id = st.get("location_id") or None
            if location_id is not None:
                exists = await conn.fetchval(
                    "SELECT location_id FROM locations WHERE location_id::text = $1 LIMIT 1", str(location_id)
                )
                location_id = str(exists) if exists else None
            notes = st.get("notes")
            if not notes:
                notes = st.get("description") or ""
            await conn.execute(
                """
                INSERT INTO day_activities (
                    day_id, location_id, custom_title, address, start_time, end_time,
                    visit_time_minutes, order_index, cost, notes, is_replaced
                )
                VALUES ($1::uuid, $2::uuid, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """,
                day_id,
                location_id,
                st.get("title") or "Локация",
                st.get("address_text") or "",
                start_time,
                end_time,
                duration,
                idx,
                float(st.get("visit_cost", 0) or 0),
                notes,
                bool(st.get("is_replaced", False)),
            )


@router.post("/save")
async def save_trip(req: SaveTripIn, current_user: dict = Depends(get_current_user)):
    # Если маршрут уже сохранён — обновляем его, а не создаём дубликат
    if req.trip_id:
        return await update_saved_trip(req.trip_id, req, current_user)

    total_cost = sum(
        float(st.get("visit_cost", 0) or 0)
        for d in req.days
        for st in d.get("stops", [])
    )
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            region_id = await _resolve_region_id(conn, req)
            transport_id = await _resolve_transport_id(conn, req.transport_type)
            payload = {
                "preferences": req.preferences,
                "free_text_wishes": req.free_text_wishes,
            }
            trip_id = await conn.fetchval(
                """
                INSERT INTO trips (
                    user_id, region_id, transport_id, title, region_name, departure_city,
                    transport_name, start_date, end_date, days_count, budget, total_cost,
                    status, is_template, ai_payload
                )
                VALUES ($1::uuid, $2::uuid, $3::uuid, $4, $5, $6, $7, $8::date, $9::date, $10, $11, $12,
                        'saved', FALSE, $13::jsonb)
                RETURNING trip_id
                """,
                current_user["id"],
                region_id,
                transport_id,
                req.title,
                req.region_name,
                req.departure_city,
                req.transport_type or "Автомобиль",
                date.fromisoformat(req.start_date),
                date.fromisoformat(req.end_date),
                len(req.days) or req.days_count,
                float(req.budget or 0),
                total_cost,
                json.dumps(payload, ensure_ascii=False),
            )
            await _insert_days_and_activities(conn, str(trip_id), req.days)
            return {"trip_id": str(trip_id), "total_cost": total_cost}


@router.put("/{trip_id}")
async def update_saved_trip(trip_id: str, req: SaveTripIn, current_user: dict = Depends(get_current_user)):
    total_cost = sum(
        float(st.get("visit_cost", 0) or 0)
        for d in req.days
        for st in d.get("stops", [])
    )
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            try:
                owner = await conn.fetchval(
                    "SELECT user_id FROM trips WHERE trip_id = $1::uuid",
                    trip_id,
                )
            except Exception:
                owner = None
            if not owner:
                raise HTTPException(status_code=404, detail="Маршрут не найден")
            if str(owner) != current_user["id"]:
                raise HTTPException(status_code=403, detail="Нет прав на изменение этого маршрута")

            await conn.execute(
                """
                UPDATE trips
                SET title = $1, total_cost = $2, days_count = $3, updated_at = NOW()
                WHERE trip_id = $4::uuid
                """,
                req.title,
                total_cost,
                len(req.days) or req.days_count,
                trip_id,
            )
            await conn.execute("DELETE FROM trip_days WHERE trip_id = $1::uuid", trip_id)
            await _insert_days_and_activities(conn, trip_id, req.days)
            return {"trip_id": trip_id, "total_cost": total_cost}


@router.delete("/{trip_id}")
async def delete_saved_trip(trip_id: str, current_user: dict = Depends(get_current_user)):
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "SELECT user_id, is_template FROM trips WHERE trip_id = $1::uuid", trip_id
            )
        except Exception:
            row = None
        if not row:
            raise HTTPException(status_code=404, detail="Маршрут не найден")
        if row["is_template"]:
            raise HTTPException(status_code=403, detail="Нельзя удалить шаблонный маршрут")
        if not row["user_id"] or str(row["user_id"]) != current_user["id"]:
            raise HTTPException(status_code=403, detail="Нет прав на удаление этого маршрута")
        await conn.execute("DELETE FROM trips WHERE trip_id = $1::uuid", trip_id)
        return {"deleted": True, "trip_id": trip_id}


@router.get("/{trip_id}")
async def get_trip(trip_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        try:
            t = await conn.fetchrow("SELECT * FROM trips WHERE trip_id = $1::uuid", trip_id)
        except Exception:
            t = None
        if not t:
            raise HTTPException(status_code=404, detail="Маршрут не найден")
        built = await _serialize_trip(conn, t, include_trip_id=True, params=None)
        # Старые сохранённые маршруты (до появления выезда/переездов/отелей)
        # дополняем в памяти, чтобы они открывались в новом формате.
        kinds = {
            _stop_kind(s.get("title", ""))
            for d in built.get("days", [])
            for s in d.get("stops", [])
        }
        if built.get("days") and (
            "departure" not in kinds or "hotel" not in kinds or "return" not in kinds
        ):
            built = await _enrich_built_trip(
                conn, built, built.get("transport_type") or "Автомобиль"
            )
        return built
