import json
from typing import Any
import asyncpg


class PostgresCatalogRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def get_all_tag_slugs(self) -> list[str]:
        query = "SELECT slug FROM tags ORDER BY id ASC;"
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query)
            return [row["slug"] for row in rows]

    async def find_candidate_destinations(
        self,
        days: int,
        travel_month: int,
        required_features: list[str],
        origin_code: str,
        tag_weights: dict[str, float],
        excluded_tags: list[str],
        exclude_destination_ids: list[int],
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        query = """
            SELECT
                d.id,
                d.name,
                d.included_subjects,
                d.hub_city_name,
                d.hub_code,
                d.lat,
                d.lon,
                d.avg_daily_cost,
                d.min_days,
                d.features,
                d.description,
                COALESCE(
                    SUM(
                        dt.weight * COALESCE((($1::jsonb) ->> t.slug)::real, 0.15)
                    ),
                    0.0
                ) AS match_score
            FROM destinations d
            LEFT JOIN destination_tags dt ON dt.destination_id = d.id
            LEFT JOIN tags t ON t.id = dt.tag_id
            WHERE
                d.min_days <= $2
                AND $3 = ANY(d.best_months)
                AND d.features @> $4::text[]
                AND UPPER(d.hub_code) != UPPER($5)
                AND NOT (d.id = ANY($6::int[]))
                AND NOT EXISTS (
                    SELECT 1
                    FROM destination_tags dt_ex
                    JOIN tags t_ex ON t_ex.id = dt_ex.tag_id
                    WHERE dt_ex.destination_id = d.id
                      AND t_ex.slug = ANY($7::text[])
                      AND dt_ex.weight >= 0.75
                )
            GROUP BY d.id
            ORDER BY match_score DESC, d.avg_daily_cost ASC
            LIMIT $8;
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(
                query,
                json.dumps(tag_weights),
                days,
                travel_month,
                required_features,
                origin_code,
                exclude_destination_ids,
                excluded_tags,
                limit,
            )
            return [dict(row) for row in rows]

    async def get_destination_by_id(self, destination_id: int) -> dict[str, Any] | None:
        query = """
            SELECT
                id, name, included_subjects, hub_city_name, hub_code,
                lat, lon, avg_daily_cost, min_days, features, best_months, description
            FROM destinations
            WHERE id = $1;
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, destination_id)
            return dict(row) if row else None

    async def get_destination_cities(self, destination_id: int) -> list[dict[str, Any]]:
        query = """
            SELECT
                id, destination_id, federal_subject, name, station_code,
                lat, lon, is_hub, transfer_from_hub_min, transfer_from_hub_cost,
                avg_daily_cost, description
            FROM cities
            WHERE destination_id = $1
            ORDER BY is_hub DESC, transfer_from_hub_min ASC, id ASC;
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, destination_id)
            return [dict(row) for row in rows]

    async def get_pois_for_cities(self, city_ids: list[int]) -> list[dict[str, Any]]:
        if not city_ids:
            return []

        query = """
            SELECT
                p.id,
                p.city_id,
                c.name AS city_name,
                c.federal_subject,
                p.name,
                p.lat,
                p.lon,
                p.duration_min,
                p.open_min,
                p.close_min,
                p.cost,
                p.tag_slug,
                p.rating,
                p.description
            FROM pois p
            JOIN cities c ON c.id = p.city_id
            WHERE p.city_id = ANY($1::int[])
            ORDER BY p.rating DESC, p.id ASC;
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, city_ids)
            return [dict(row) for row in rows]