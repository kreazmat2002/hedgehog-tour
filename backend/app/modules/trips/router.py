import json
from datetime import date, timedelta
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.db import get_pool
from app.modules.auth.router import get_current_user

router = APIRouter(prefix="/api/trips", tags=["trips"])


class SearchParamsIn(BaseModel):
    departure_city: str
    start_date: str
    end_date: str
    budget: float
    transport_type: str
    preferences: Dict[str, List[str]] = {}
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
    title: str
    region_name: str
    departure_city: str
    start_date: str
    end_date: str
    days_count: int
    budget: float
    total_cost: float
    transport_type: str
    preferences: Dict[str, List[str]] = {}
    free_text_wishes: str = ""
    days: List[dict]


def _add_minutes(hhmm: str, minutes: int) -> str:
    h, m = map(int, hhmm.split(":"))
    total = (h * 60 + m + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


@router.post("/regions")
async def list_regions(_params: SearchParamsIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT region_id, slug, name, summary, min_budget FROM regions ORDER BY name ASC"
        )
    return [
        {
            "id": str(r["region_id"]),
            "slug": r["slug"],
            "name": r["name"],
            "summary": r["summary"],
            "min_budget": float(r["min_budget"]),
        }
        for r in rows
    ]


@router.get("/regions/{region_id}/city-variants")
async def list_city_variants(region_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT variant_id, region_id, title, cities_sequence, description, days_count, estimated_cost
            FROM city_route_variants
            WHERE region_id = $1::uuid
            ORDER BY title ASC
            """,
            region_id,
        )
    return [
        {
            "id": str(r["variant_id"]),
            "region_id": str(r["region_id"]),
            "title": r["title"],
            "cities_sequence": list(r["cities_sequence"] or []),
            "description": r["description"],
            "days_count": int(r["days_count"]),
            "estimated_cost": float(r["estimated_cost"]),
        }
        for r in rows
    ]


@router.post("/build")
async def build_trip(req: BuildTripIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        region = await conn.fetchrow("SELECT region_id, name FROM regions WHERE region_id = $1::uuid", req.region_id)
        if not region:
            raise HTTPException(status_code=404, detail="Регион не найден")

        variant = None
        if req.variant_id:
            variant = await conn.fetchrow(
                "SELECT title, cities_sequence, days_count FROM city_route_variants WHERE variant_id = $1::uuid",
                req.variant_id,
            )

        locs = await conn.fetch(
            """
            SELECT location_id, city_name, title, category_label, address_text, visit_duration_minutes, visit_cost
            FROM locations
            WHERE region_id = $1::uuid
            ORDER BY title ASC
            """,
            req.region_id,
        )

    start_d = date.fromisoformat(req.params.start_date)
    end_d = date.fromisoformat(req.params.end_date)
    days_count = min(max(1, (end_d - start_d).days + 1), int(variant["days_count"]) if variant else 3)
    cities = list(variant["cities_sequence"]) if variant and variant["cities_sequence"] else [region["name"]]

    loc_rows = [dict(x) for x in locs]
    if not loc_rows:
        loc_rows = [
            {
                "location_id": None,
                "city_name": cities[0],
                "title": f"Главная локация ({cities[0]})",
                "category_label": "Природа",
                "address_text": f"{region['name']}, {cities[0]}",
                "visit_duration_minutes": 120,
                "visit_cost": 500,
            }
        ]

    days_out = []
    total_cost = 0.0
    for d_idx in range(days_count):
        cur_date = start_d + timedelta(days=d_idx)
        cur_city = cities[d_idx % len(cities)]
        cur_time = "09:00"
        stops = []

        for s_idx in range(2):
            loc = loc_rows[(d_idx * 2 + s_idx) % len(loc_rows)]
            dur = int(loc["visit_duration_minutes"])
            cost = float(loc["visit_cost"])
            stops.append(
                {
                    "stop_id": f"temp-{d_idx}-{s_idx}",
                    "location_id": str(loc["location_id"]) if loc["location_id"] else None,
                    "order_index": s_idx,
                    "start_time": cur_time,
                    "visit_duration_minutes": dur,
                    "visit_cost": cost,
                    "city_name": loc["city_name"] or cur_city,
                    "title": loc["title"],
                    "address_text": loc["address_text"],
                    "is_replaced": False,
                }
            )
            total_cost += cost
            cur_time = _add_minutes(cur_time, dur + 30)

        days_out.append(
            {
                "day_number": d_idx + 1,
                "day_date": cur_date.isoformat(),
                "day_title": f"День {d_idx + 1} · {cur_city}",
                "stops": stops,
            }
        )

    trip_title = variant["title"] if variant else f"Маршрут: {region['name']}"
    return {
        "trip_id": None,
        "region_id": str(region["region_id"]),
        "title": trip_title,
        "region_name": region["name"],
        "departure_city": req.params.departure_city,
        "start_date": req.params.start_date,
        "end_date": req.params.end_date,
        "days_count": days_count,
        "budget": req.params.budget,
        "total_cost": total_cost,
        "transport_type": req.params.transport_type,
        "preferences": req.params.preferences,
        "free_text_wishes": req.params.free_text_wishes,
        "is_saved": False,
        "days": days_out,
    }


@router.get("/locations/{location_id}")
async def get_location_details(location_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        loc = await conn.fetchrow("SELECT * FROM locations WHERE location_id = $1::uuid", location_id)
        if not loc:
            raise HTTPException(status_code=404, detail="Локация не найдена")

        reviews = await conn.fetch(
            "SELECT review_id, author_name, comment_text, review_date FROM location_reviews WHERE location_id = $1::uuid",
            location_id,
        )
        features = await conn.fetch(
            "SELECT tip_text FROM location_features WHERE location_id = $1::uuid",
            location_id,
        )
        alternatives = await conn.fetch(
            """
            SELECT location_id, city_name, title, category_label, address_text, visit_duration_minutes, visit_cost
            FROM locations
            WHERE region_id = $1 AND location_id <> $2::uuid
            LIMIT 3
            """,
            loc["region_id"],
            location_id,
        )

    return {
        "location_id": str(loc["location_id"]),
        "region_id": str(loc["region_id"]) if loc["region_id"] else None,
        "city_name": loc["city_name"],
        "title": loc["title"],
        "category_label": loc["category_label"],
        "address_text": loc["address_text"],
        "description": loc["description"],
        "visit_duration_minutes": int(loc["visit_duration_minutes"]),
        "visit_cost": float(loc["visit_cost"]),
        "rating": float(loc["rating"]),
        "reviews": [
            {
                "review_id": str(r["review_id"]),
                "author_name": r["author_name"],
                "comment_text": r["comment_text"],
                "review_date": r["review_date"],
            }
            for r in reviews
        ],
        "features": [f["tip_text"] for f in features],
        "alternatives": [
            {
                "location_id": str(a["location_id"]),
                "city_name": a["city_name"],
                "title": a["title"],
                "category_label": a["category_label"],
                "address_text": a["address_text"],
                "visit_duration_minutes": int(a["visit_duration_minutes"]),
                "visit_cost": float(a["visit_cost"]),
            }
            for a in alternatives
        ],
    }


@router.post("/day/preview-changes")
async def preview_day_changes(req: PreviewReplaceIn):
    pool = get_pool()
    async with pool.acquire() as conn:
        new_loc = await conn.fetchrow(
            """
            SELECT location_id, city_name, title, address_text, visit_duration_minutes, visit_cost
            FROM locations
            WHERE location_id = $1::uuid
            """,
            req.replacement_location_id,
        )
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
            stop["city_name"] = new_loc["city_name"]
            stop["title"] = new_loc["title"]
            stop["address_text"] = new_loc["address_text"]
            stop["visit_duration_minutes"] = int(new_loc["visit_duration_minutes"])
            stop["visit_cost"] = float(new_loc["visit_cost"])
            stop["is_replaced"] = True
        cur_time = _add_minutes(cur_time, int(stop.get("visit_duration_minutes", 90)) + 30)

    day_total_cost = sum(float(s.get("visit_cost", 0)) for s in updated)
    day_total_minutes = sum(int(s.get("visit_duration_minutes", 0)) for s in updated)

    return {
        "preview_stops": updated,
        "day_total_cost": day_total_cost,
        "day_total_minutes": day_total_minutes,
    }


@router.post("/save")
async def save_trip(req: SaveTripIn, current_user: dict = Depends(get_current_user)):
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            total_cost = sum(
                float(st.get("visit_cost", 0))
                for d in req.days
                for st in d.get("stops", [])
            )
            trip_id = await conn.fetchval(
                """
                INSERT INTO trips (
                    user_id, title, region_name, departure_city, start_date, end_date,
                    days_count, budget, total_cost, transport_type, preferences, free_text_wishes, is_saved
                )
                VALUES ($1::uuid, $2, $3, $4, $5::date, $6::date, $7, $8, $9, $10, $11::jsonb, $12, TRUE)
                RETURNING trip_id
                """,
                current_user["id"],
                req.title,
                req.region_name,
                req.departure_city,
                req.start_date,
                req.end_date,
                req.days_count,
                req.budget,
                total_cost,
                req.transport_type,
                json.dumps(req.preferences, ensure_ascii=False),
                req.free_text_wishes,
            )

            for d in req.days:
                day_id = await conn.fetchval(
                    """
                    INSERT INTO trip_days (trip_id, day_number, day_date, day_title)
                    VALUES ($1, $2, $3::date, $4)
                    RETURNING day_id
                    """,
                    trip_id,
                    int(d["day_number"]),
                    d["day_date"],
                    d["day_title"],
                )
                for idx, st in enumerate(d.get("stops", [])):
                    await conn.execute(
                        """
                        INSERT INTO trip_stops (
                            day_id, location_id, order_index, start_time,
                            visit_duration_minutes, visit_cost, city_name, title, address_text, is_replaced
                        )
                        VALUES ($1, $2::uuid, $3, $4, $5, $6, $7, $8, $9, $10)
                        """,
                        day_id,
                        st.get("location_id"),
                        idx,
                        st["start_time"],
                        int(st.get("visit_duration_minutes", 90)),
                        float(st.get("visit_cost", 0)),
                        st.get("city_name", ""),
                        st["title"],
                        st["address_text"],
                        bool(st.get("is_replaced", False)),
                    )

            return {"trip_id": str(trip_id), "total_cost": total_cost}


@router.put("/{trip_id}")
async def update_saved_trip(trip_id: str, req: SaveTripIn, current_user: dict = Depends(get_current_user)):
    pool = get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            owner = await conn.fetchval(
                "SELECT user_id FROM trips WHERE trip_id = $1::uuid",
                trip_id,
            )
            if not owner:
                raise HTTPException(status_code=404, detail="Маршрут не найден")
            if str(owner) != current_user["id"]:
                raise HTTPException(status_code=403, detail="Нет прав на изменение этого маршрута")

            total_cost = sum(
                float(st.get("visit_cost", 0))
                for d in req.days
                for st in d.get("stops", [])
            )

            await conn.execute(
                """
                UPDATE trips
                SET title = $1, total_cost = $2, days_count = $3
                WHERE trip_id = $4::uuid
                """,
                req.title,
                total_cost,
                len(req.days),
                trip_id,
            )

            await conn.execute("DELETE FROM trip_days WHERE trip_id = $1::uuid", trip_id)

            for d in req.days:
                day_id = await conn.fetchval(
                    """
                    INSERT INTO trip_days (trip_id, day_number, day_date, day_title)
                    VALUES ($1::uuid, $2, $3::date, $4)
                    RETURNING day_id
                    """,
                    trip_id,
                    int(d["day_number"]),
                    d["day_date"],
                    d["day_title"],
                )
                for idx, st in enumerate(d.get("stops", [])):
                    await conn.execute(
                        """
                        INSERT INTO trip_stops (
                            day_id, location_id, order_index, start_time,
                            visit_duration_minutes, visit_cost, city_name, title, address_text, is_replaced
                        )
                        VALUES ($1, $2::uuid, $3, $4, $5, $6, $7, $8, $9, $10)
                        """,
                        day_id,
                        st.get("location_id"),
                        idx,
                        st["start_time"],
                        int(st.get("visit_duration_minutes", 90)),
                        float(st.get("visit_cost", 0)),
                        st.get("city_name", ""),
                        st["title"],
                        st["address_text"],
                        bool(st.get("is_replaced", False)),
                    )

            return {"trip_id": trip_id, "total_cost": total_cost}


@router.get("/{trip_id}")
async def get_trip(trip_id: str):
    pool = get_pool()
    async with pool.acquire() as conn:
        t = await conn.fetchrow("SELECT * FROM trips WHERE trip_id = $1::uuid", trip_id)
        if not t:
            raise HTTPException(status_code=404, detail="Маршрут не найден")

        day_rows = await conn.fetch(
            "SELECT day_id, day_number, day_date, day_title FROM trip_days WHERE trip_id = $1::uuid ORDER BY day_number ASC",
            trip_id,
        )
        days_out = []
        for d in day_rows:
            stop_rows = await conn.fetch(
                "SELECT * FROM trip_stops WHERE day_id = $1::uuid ORDER BY order_index ASC",
                d["day_id"],
            )
            days_out.append(
                {
                    "day_number": int(d["day_number"]),
                    "day_date": d["day_date"].isoformat(),
                    "day_title": d["day_title"],
                    "stops": [
                        {
                            "stop_id": str(s["stop_id"]),
                            "location_id": str(s["location_id"]) if s["location_id"] else None,
                            "order_index": int(s["order_index"]),
                            "start_time": s["start_time"],
                            "visit_duration_minutes": int(s["visit_duration_minutes"]),
                            "visit_cost": float(s["visit_cost"]),
                            "city_name": s["city_name"] or "",
                            "title": s["title"],
                            "address_text": s["address_text"],
                            "is_replaced": bool(s["is_replaced"]),
                        }
                        for s in stop_rows
                    ],
                }
            )

    prefs = t["preferences"]
    if isinstance(prefs, str):
        prefs = json.loads(prefs)

    return {
        "trip_id": str(t["trip_id"]),
        "title": t["title"],
        "region_name": t["region_name"],
        "departure_city": t["departure_city"],
        "start_date": t["start_date"].isoformat(),
        "end_date": t["end_date"].isoformat(),
        "days_count": int(t["days_count"]),
        "budget": float(t["budget"]),
        "total_cost": float(t["total_cost"]),
        "transport_type": t["transport_type"],
        "preferences": prefs or {},
        "free_text_wishes": t["free_text_wishes"] or "",
        "is_saved": bool(t["is_saved"]),
        "days": days_out,
    }