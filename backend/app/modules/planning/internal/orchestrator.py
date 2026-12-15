import asyncio
import random
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from modules.planning.contracts import (
    CityStaySummary,
    DayPlanState,
    DestinationCandidateDTO,
    DestinationSearchQuery,
    GeneratedRouteDTO,
    RouteBuildCommand,
    RouteLocationsPatchCommand,
    RouteStopState,
    TransportType,
)


# --- Внутренние контракты зависимостей оркестратора ---

class ICatalogRepository(Protocol):
    async def get_all_tag_slugs(self) -> list[str]: ...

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
    ) -> list[dict[str, Any]]: ...

    async def get_destination_by_id(self, destination_id: int) -> dict[str, Any] | None: ...

    async def get_destination_cities(self, destination_id: int) -> list[dict[str, Any]]: ...

    async def get_pois_for_cities(self, city_ids: list[int]) -> list[dict[str, Any]]: ...


class ITicketClient(Protocol):
    async def get_roundtrip_price(
        self,
        origin_code: str,
        dest_code: str,
        date_start: date,
        date_end: date,
        transport: TransportType,
    ) -> int | None: ...


class ILLMClient(Protocol):
    async def parse_preferences(
        self,
        free_text: str,
        available_tags: list[str],
    ) -> dict[str, Any]:
        """
        Возвращает структуру:
        {
            "tag_weights": {"nature": 0.9, ...},
            "required_features": ["mountains"],
            "excluded_tags": ["history"],
            "excluded_transports": ["bus"]
        }
        """
        ...

    async def generate_destination_pitches(
        self,
        candidates: list[dict[str, Any]],
        free_text: str | None,
        selected_tags: list[str],
    ) -> dict[int, str]:
        """Возвращает словарь {destination_id: 'персональное описание'}."""
        ...

    async def generate_guide_text(self, route: GeneratedRouteDTO) -> str:
        """Превращает собранное расписание по городам и дням в связный путеводитель."""
        ...


class IRouteSolver(Protocol):
    def solve(
        self,
        hub_lat: float,
        hub_lon: float,
        cities: list[dict[str, Any]],
        pois: list[dict[str, Any]],
        days_count: int,
        daily_budget_limit: int,
    ) -> list[DayPlanState]: ...


@dataclass
class _PreferenceProfile:
    tag_weights: dict[str, float] = field(default_factory=dict)
    required_features: list[str] = field(default_factory=list)
    excluded_tags: list[str] = field(default_factory=list)
    excluded_transports: list[str] = field(default_factory=list)


# --- Основной класс оркестратора ---

class TravelRouteOrchestrator:
    def __init__(
        self,
        catalog_repo: ICatalogRepository,
        ticket_client: ITicketClient,
        llm_client: ILLMClient,
        solver: IRouteSolver,
    ) -> None:
        self._repo = catalog_repo
        self._tickets = ticket_client
        self._llm = llm_client
        self._solver = solver

    async def _build_preference_profile(
        self,
        selected_tags: list[str],
        free_text: str | None,
    ) -> _PreferenceProfile:
        profile = _PreferenceProfile(
            tag_weights={slug: 1.0 for slug in selected_tags},
        )
        if not free_text or not free_text.strip():
            return profile

        available_tags = await self._repo.get_all_tag_slugs()
        parsed = await self._llm.parse_preferences(
            free_text=free_text.strip(),
            available_tags=available_tags,
        )

        for slug, raw_weight in parsed.get("tag_weights", {}).items():
            if slug in available_tags:
                weight = max(0.0, min(1.0, float(raw_weight)))
                profile.tag_weights[slug] = max(profile.tag_weights.get(slug, 0.0), weight)

        profile.required_features = list(dict.fromkeys(parsed.get("required_features", [])))
        profile.excluded_tags = [
            slug for slug in parsed.get("excluded_tags", [])
            if slug in available_tags and slug not in selected_tags
        ]
        profile.excluded_transports = list(parsed.get("excluded_transports", []))
        return profile

    async def recommend_destinations(
        self,
        query: DestinationSearchQuery,
    ) -> list[DestinationCandidateDTO]:
        days = max(1, (query.date_end - query.date_start).days)
        profile = await self._build_preference_profile(query.selected_tags, query.free_text)

        if query.transport in profile.excluded_transports:
            return []

        # 1. Отбираем расширенный пул кандидатов из БД (включая объединённые макрорегионы)
        candidates = await self._repo.find_candidate_destinations(
            days=days,
            travel_month=query.date_start.month,
            required_features=profile.required_features,
            origin_code=query.origin_code.upper(),
            tag_weights=profile.tag_weights,
            excluded_tags=profile.excluded_tags,
            exclude_destination_ids=query.exclude_destination_ids,
            limit=10,
        )
        if not candidates:
            return []

        # 2. Добавляем контролируемую вариативность ±20%, чтобы при повторных запросах топ-5 обновлялся
        candidates.sort(
            key=lambda item: max(float(item.get("match_score", 0.1)), 0.1) * random.uniform(0.8, 1.2),
            reverse=True,
        )

        # 3. Асинхронно запрашиваем стоимость билетов туда-обратно до опорного хаба каждого направления
        ticket_tasks = [
            self._tickets.get_roundtrip_price(
                origin_code=query.origin_code.upper(),
                dest_code=dest["hub_code"],
                date_start=query.date_start,
                date_end=query.date_end,
                transport=query.transport,
            )
            for dest in candidates
        ]
        ticket_prices = await asyncio.gather(*ticket_tasks, return_exceptions=True)

        # 4. Отсекаем направления, где после покупки билетов не хватает на проживание и питание
        approved: list[dict[str, Any]] = []
        for dest, road_cost in zip(candidates, ticket_prices):
            # gather(..., return_exceptions=True) может вернуть BaseException
            # (например, CancelledError), поэтому оставляем только числовой результат.
            if not isinstance(road_cost, (int, float)):
                continue

            daily_left = (query.budget - road_cost) / days
            if daily_left < dest["avg_daily_cost"]:
                continue

            approved.append({
                **dest,
                "road_cost": int(road_cost),
                "daily_budget_left": int(daily_left),
            })
            if len(approved) == 5:
                break

        if not approved:
            return []

        # 5. Генерируем персональные обоснования под запрос пользователя для 5 отобранных карточек
        pitches_by_id: dict[int, str] = {}
        try:
            pitches_by_id = await self._llm.generate_destination_pitches(
                candidates=approved,
                free_text=query.free_text,
                selected_tags=query.selected_tags,
            )
        except Exception:
            # При временном сбое LLM используем базовое описание направления из БД
            pitches_by_id = {}

        return [
            DestinationCandidateDTO(
                destination_id=item["id"],
                name=item["name"],
                included_subjects=list(item["included_subjects"]),
                hub_city=item["hub_city_name"],
                hub_code=item["hub_code"],
                road_cost=item["road_cost"],
                daily_budget_left=item["daily_budget_left"],
                match_score=round(float(item.get("match_score", 0.0)), 2),
                pitch=pitches_by_id.get(item["id"]) or str(item.get("description") or ""),
            )
            for item in approved
        ]

    async def generate_route(self, command: RouteBuildCommand) -> GeneratedRouteDTO:
        dest = await self._repo.get_destination_by_id(command.destination_id)
        if not dest:
            raise ValueError(f"Направление с id={command.destination_id} не найдено в справочнике.")

        all_cities = await self._repo.get_destination_cities(command.destination_id)
        if not all_cities:
            raise ValueError(f"Для направления '{dest['name']}' не заведены города.")

        # Если пользователь указал конкретные города внутри макрорегиона — ограничиваемся ими,
        # иначе передаём все города направления, чтобы солвер сам выбрал оптимальную комбинацию.
        if command.preferred_city_ids:
            preferred_set = set(command.preferred_city_ids)
            target_cities = [c for c in all_cities if c["id"] in preferred_set]
            if not target_cities:
                target_cities = all_cities
        else:
            target_cities = all_cities

        city_ids = [c["id"] for c in target_cities]
        raw_pois = await self._repo.get_pois_for_cities(city_ids)
        if not raw_pois:
            raise ValueError(f"В выбранных городах направления '{dest['name']}' нет точек интереса.")

        profile = await self._build_preference_profile(command.selected_tags, command.free_text)
        cities_by_id = {c["id"]: c for c in target_cities}

        # Исключаем категории из негативных фильтров и точки, превышающие половину всего бюджета
        max_single_poi_cost = int(command.remaining_budget * 0.5)
        filtered_pois = [
            poi for poi in raw_pois
            if poi.get("tag_slug") not in profile.excluded_tags
            and poi.get("cost", 0) <= max_single_poi_cost
        ]
        if not filtered_pois:
            filtered_pois = raw_pois

        scored_pois = self._score_pois(
            pois=filtered_pois,
            cities_by_id=cities_by_id,
            tag_weights=profile.tag_weights,
            remaining_budget=command.remaining_budget,
            days_count=command.days_count,
            jitter=0.25,
        )

        daily_budget_limit = max(0, command.remaining_budget // command.days_count)
        schedule = self._solver.solve(
            hub_lat=dest["lat"],
            hub_lon=dest["lon"],
            cities=target_cities,
            pois=scored_pois,
            days_count=command.days_count,
            daily_budget_limit=daily_budget_limit,
        )

        selected_cities = self._summarize_visited_cities(schedule, cities_by_id)

        route = GeneratedRouteDTO(
            destination_id=dest["id"],
            destination_name=dest["name"],
            included_subjects=list(dest["included_subjects"]),
            hub_lat=dest["lat"],
            hub_lon=dest["lon"],
            days_count=command.days_count,
            remaining_budget=command.remaining_budget,
            tag_weights=profile.tag_weights,
            selected_cities=selected_cities,
            schedule=schedule,
        )

        if command.generate_guide_text and schedule:
            try:
                route.guide_text = await self._llm.generate_guide_text(route)
            except Exception:
                route.guide_text = self._build_fallback_guide_text(route)

        return route

    async def modify_route(self, command: RouteLocationsPatchCommand) -> GeneratedRouteDTO:
        plan = command.current_route
        all_cities = await self._repo.get_destination_cities(plan.destination_id)
        cities_by_id = {c["id"]: c for c in all_cities}
        all_pois = await self._repo.get_pois_for_cities(list(cities_by_id.keys()))
        poi_by_id = {p["id"]: p for p in all_pois}

        removed_set = set(command.removed_poi_ids)
        pinned_set = set(command.pinned_poi_ids) | set(command.added_poi_ids)

        boost_tag: str | None = None
        boost_city_id: int | None = None

        # Если запрошена замена конкретной точки — удаляем её и повышаем вес аналогов из того же города/тега
        if command.replace_poi_id and command.replace_poi_id in poi_by_id:
            target_poi = poi_by_id[command.replace_poi_id]
            removed_set.add(command.replace_poi_id)
            pinned_set.discard(command.replace_poi_id)
            boost_tag = target_poi.get("tag_slug")
            boost_city_id = target_poi.get("city_id")

        # Все уже присутствующие в маршруте точки, которые не были удалены, остаются в приоритете
        for day in plan.schedule:
            for stop in day.stops:
                if stop.poi_id not in removed_set:
                    pinned_set.add(stop.poi_id)

        available_pois = [p for p in all_pois if p["id"] not in removed_set]
        scored_pois = self._score_pois(
            pois=available_pois,
            cities_by_id=cities_by_id,
            tag_weights=plan.tag_weights,
            remaining_budget=plan.remaining_budget,
            days_count=plan.days_count,
            pinned_ids=pinned_set,
            boost_tag=boost_tag,
            boost_city_id=boost_city_id,
            jitter=0.15,
        )

        daily_budget_limit = max(0, plan.remaining_budget // plan.days_count)
        new_schedule = self._solver.solve(
            hub_lat=plan.hub_lat,
            hub_lon=plan.hub_lon,
            cities=all_cities,
            pois=scored_pois,
            days_count=plan.days_count,
            daily_budget_limit=daily_budget_limit,
        )

        selected_cities = self._summarize_visited_cities(new_schedule, cities_by_id)
        updated_plan = plan.model_copy(
            update={
                "selected_cities": selected_cities,
                "schedule": new_schedule,
            }
        )

        if command.refresh_guide_text and new_schedule:
            try:
                updated_plan.guide_text = await self._llm.generate_guide_text(updated_plan)
            except Exception:
                updated_plan.guide_text = self._build_fallback_guide_text(updated_plan)

        return updated_plan

    @staticmethod
    def _score_pois(
        pois: list[dict[str, Any]],
        cities_by_id: dict[int, dict[str, Any]],
        tag_weights: dict[str, float],
        remaining_budget: int,
        days_count: int,
        pinned_ids: set[int] | None = None,
        boost_tag: str | None = None,
        boost_city_id: int | None = None,
        jitter: float = 0.2,
    ) -> list[dict[str, Any]]:
        pinned_ids = pinned_ids or set()
        daily_budget = remaining_budget / max(1, days_count)
        scored: list[dict[str, Any]] = []

        for poi in pois:
            item = dict(poi)
            city = cities_by_id.get(item["city_id"], {})
            item["city_name"] = city.get("name", item.get("city_name", ""))
            item["federal_subject"] = city.get("federal_subject", item.get("federal_subject", ""))

            if item["id"] in pinned_ids:
                item["is_pinned"] = True
                item["score"] = 100.0
                scored.append(item)
                continue

            item["is_pinned"] = False
            tag_relevance = tag_weights.get(item.get("tag_slug", ""), 0.35)
            rating_factor = float(item.get("rating", 4.5)) / 5.0
            base_score = 0.65 * tag_relevance + 0.35 * rating_factor

            if boost_tag and item.get("tag_slug") == boost_tag:
                base_score += 0.5
            if boost_city_id and item.get("city_id") == boost_city_id:
                base_score += 0.3

            # Лёгкий штраф за дорогой трансфер до удалённого города, если бюджет ограничен
            transfer_cost = city.get("transfer_from_hub_cost", 0)
            if daily_budget > 0 and transfer_cost > daily_budget * 0.35:
                base_score *= 0.85

            item["score"] = max(0.1, base_score) * random.uniform(1.0 - jitter, 1.0 + jitter)
            scored.append(item)

        return scored

    @staticmethod
    def _summarize_visited_cities(
        schedule: list[DayPlanState],
        cities_by_id: dict[int, dict[str, Any]],
    ) -> list[CityStaySummary]:
        days_per_city: dict[int, set[int]] = {}
        for day_plan in schedule:
            for stop in day_plan.stops:
                days_per_city.setdefault(stop.city_id, set()).add(day_plan.day)

        summaries: list[CityStaySummary] = []
        for city_id, visited_days in days_per_city.items():
            city = cities_by_id.get(city_id)
            if not city:
                continue
            summaries.append(
                CityStaySummary(
                    city_id=city_id,
                    city_name=city["name"],
                    federal_subject=city["federal_subject"],
                    days_visited=len(visited_days),
                    transfer_from_hub_min=city.get("transfer_from_hub_min", 0),
                    transfer_from_hub_cost=city.get("transfer_from_hub_cost", 0),
                )
            )

        summaries.sort(key=lambda c: c.days_visited, reverse=True)
        return summaries

    @staticmethod
    def _build_fallback_guide_text(route: GeneratedRouteDTO) -> str:
        cities_list = ", ".join(c.city_name for c in route.selected_cities)
        return (
            f"Маршрут по направлению «{route.destination_name}» ({', '.join(route.included_subjects)}) "
            f"на {route.days_count} дн. В программе: {cities_list}."
        )