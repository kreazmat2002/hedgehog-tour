import argparse
import asyncio
import json
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Any

# Добавляем backend/app в PYTHONPATH для запуска из любой директории
APP_DIR = Path(__file__).resolve().parent / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from config import get_settings
from db import db
from modules.planning.contracts import (
    CityStaySummary,
    DayPlanState,
    DestinationCandidateDTO,
    DestinationSearchQuery,
    GeneratedRouteDTO,
    NoSuitableDestinationsError,
    PlanningError,
    RouteBuildCommand,
    RouteBuildError,
    RouteLocationsPatchCommand,
    RouteStopState,
)
from modules.planning.facade import IRoutePlanningFacade

STATE_FILE = Path(__file__).resolve().parent / ".cli_trip_state.json"


# --- Временный sandbox-адаптер фасада (работает с вашей БД до готовности planning/internal/*) ---

class SandboxPlanningFacade:
    """
    Реализует контракт IRoutePlanningFacade напрямую поверх PostgreSQL,
    чтобы тестировать сценарии модуля trips до написания solver_ortools и llm_client.
    """

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    async def recommend_destinations(
        self, query: DestinationSearchQuery
    ) -> list[DestinationCandidateDTO]:
        days = max(1, (query.date_end - query.date_start).days)
        tag_weights = {slug: 1.0 for slug in query.selected_tags}

        # Простая эвристика по free_text для теста без LLM
        required_features: list[str] = []
        if query.free_text:
            text_lower = query.free_text.lower()
            if "гор" in text_lower:
                required_features.append("mountains")
            if "мор" in text_lower:
                required_features.append("sea")
            if "озер" in text_lower or "озёр" in text_lower:
                required_features.append("lake")

        sql = """
            SELECT
                d.id, d.name, d.included_subjects, d.hub_city_name, d.hub_code,
                d.lat, d.lon, d.avg_daily_cost, d.description,
                COALESCE(SUM(dt.weight * COALESCE((($1::jsonb) ->> t.slug)::real, 0.2)), 0) AS score
            FROM destinations d
            LEFT JOIN destination_tags dt ON dt.destination_id = d.id
            LEFT JOIN tags t ON t.id = dt.tag_id
            WHERE
                d.min_days <= $2
                AND $3 = ANY(d.best_months)
                AND d.features @> $4::text[]
                AND d.hub_code != $5
                AND NOT (d.id = ANY($6::int[]))
            GROUP BY d.id
            ORDER BY score DESC
            LIMIT 10;
        """
        async with db.pool.acquire() as conn:
            rows = await conn.fetch(
                sql,
                json.dumps(tag_weights),
                days,
                query.date_start.month,
                required_features,
                query.origin_code.upper(),
                query.exclude_destination_ids,
            )

        candidates = [dict(r) for r in rows]
        # Добавляем контролируемый шум ±20% для вариативности при повторном поиске
        candidates.sort(
            key=lambda x: max(float(x["score"]), 0.1) * random.uniform(0.8, 1.2),
            reverse=True,
        )

        # Базовые координаты хаба отправления для мок-расчёта стоимости билета
        origin_coords = {"LED": (59.93, 30.31), "MOW": (55.75, 37.61), "SVX": (56.83, 60.60)}
        olat, olon = origin_coords.get(query.origin_code.upper(), (55.75, 37.61))
        rate = {"plane": 6.2, "train": 4.0, "bus": 2.8}[query.transport]

        results: list[DestinationCandidateDTO] = []
        for item in candidates:
            dist = self._haversine_km(olat, olon, item["lat"], item["lon"])
            road_cost = int(round((2500 + dist * rate) * 2, -2))
            daily_left = (query.budget - road_cost) / days
            if daily_left < item["avg_daily_cost"]:
                continue

            results.append(
                DestinationCandidateDTO(
                    destination_id=item["id"],
                    name=item["name"],
                    included_subjects=list(item["included_subjects"]),
                    hub_city=item["hub_city_name"],
                    hub_code=item["hub_code"],
                    road_cost=road_cost,
                    daily_budget_left=int(daily_left),
                    match_score=round(float(item["score"]), 2),
                    pitch=item["description"],
                )
            )
            if len(results) == 5:
                break

        if not results:
            raise NoSuitableDestinationsError("Не найдено направлений под указанный бюджет и параметры.")
        return results

    async def build_route(self, command: RouteBuildCommand) -> GeneratedRouteDTO:
        async with db.pool.acquire() as conn:
            dest = await conn.fetchrow("SELECT * FROM destinations WHERE id = $1;", command.destination_id)
            if not dest:
                raise RouteBuildError(f"Направление id={command.destination_id} не найдено.")

            cities_rows = await conn.fetch(
                "SELECT * FROM cities WHERE destination_id = $1 ORDER BY is_hub DESC, id ASC;",
                command.destination_id,
            )
            if command.preferred_city_ids:
                cities_rows = [c for c in cities_rows if c["id"] in command.preferred_city_ids]

            city_ids = [c["id"] for c in cities_rows]
            pois_rows = await conn.fetch(
                """
                SELECT p.*, c.name AS city_name, c.federal_subject
                FROM pois p
                JOIN cities c ON c.id = p.city_id
                WHERE p.city_id = ANY($1::int[])
                ORDER BY p.rating DESC, p.id ASC;
                """,
                city_ids,
            )

        weights = {slug: 1.0 for slug in command.selected_tags}
        pois = [dict(p) for p in pois_rows]
        cities_map = {c["id"]: dict(c) for c in cities_rows}

        return self._pack_schedule(
            dest=dict(dest),
            cities_map=cities_map,
            pois=pois,
            days_count=command.days_count,
            remaining_budget=command.remaining_budget,
            tag_weights=weights,
            pinned_ids=set(),
        )

    async def update_route_locations(
        self, command: RouteLocationsPatchCommand
    ) -> GeneratedRouteDTO:
        route = command.current_route
        removed = set(command.removed_poi_ids)
        pinned = set(command.pinned_poi_ids) | set(command.added_poi_ids)

        async with db.pool.acquire() as conn:
            dest = await conn.fetchrow("SELECT * FROM destinations WHERE id = $1;", route.destination_id)
            cities_rows = await conn.fetch(
                "SELECT * FROM cities WHERE destination_id = $1;", route.destination_id
            )
            pois_rows = await conn.fetch(
                """
                SELECT p.*, c.name AS city_name, c.federal_subject
                FROM pois p
                JOIN cities c ON c.id = p.city_id
                WHERE c.destination_id = $1;
                """,
                route.destination_id,
            )

        all_pois = [dict(p) for p in pois_rows]
        poi_by_id = {p["id"]: p for p in all_pois}
        boost_tag: str | None = None

        if command.replace_poi_id and command.replace_poi_id in poi_by_id:
            removed.add(command.replace_poi_id)
            pinned.discard(command.replace_poi_id)
            boost_tag = poi_by_id[command.replace_poi_id]["tag_slug"]

        for day in route.schedule:
            for stop in day.stops:
                if stop.poi_id not in removed:
                    pinned.add(stop.poi_id)

        available_pois = [p for p in all_pois if p["id"] not in removed]
        available_pois.sort(
            key=lambda p: (
                1 if p["id"] in pinned else 0,
                1 if (boost_tag and p["tag_slug"] == boost_tag) else 0,
                p["rating"] * random.uniform(0.85, 1.15),
            ),
            reverse=True,
        )

        updated = self._pack_schedule(
            dest=dict(dest),
            cities_map={c["id"]: dict(c) for c in cities_rows},
            pois=available_pois,
            days_count=route.days_count,
            remaining_budget=route.remaining_budget,
            tag_weights=route.tag_weights,
            pinned_ids=pinned,
        )
        if command.refresh_guide_text:
            cities_str = ", ".join(c.city_name for c in updated.selected_cities)
            updated.guide_text = (
                f"[Обновлённый гид] Маршрут по направлению «{updated.destination_name}» "
                f"охватывает города: {cities_str}. Расписание перестроено с учётом ваших правок."
            )
        else:
            updated.guide_text = route.guide_text
        return updated

    @staticmethod
    def _pack_schedule(
        dest: dict[str, Any],
        cities_map: dict[int, dict[str, Any]],
        pois: list[dict[str, Any]],
        days_count: int,
        remaining_budget: int,
        tag_weights: dict[str, float],
        pinned_ids: set[int],
    ) -> GeneratedRouteDTO:
        # Группируем точки по городам, чтобы в один день не делать лишних переездов
        by_city: dict[int, list[dict[str, Any]]] = {}
        for p in pois:
            by_city.setdefault(p["city_id"], []).append(p)

        city_order = sorted(
            by_city.keys(),
            key=lambda cid: sum(1 for x in by_city[cid] if x["id"] in pinned_ids),
            reverse=True,
        )

        schedule: list[DayPlanState] = []
        city_days_counter: dict[int, int] = {}

        for day_idx in range(days_count):
            if not city_order:
                break
            cid = city_order[day_idx % len(city_order)]
            city_pois = by_city[cid]
            if not city_pois:
                continue

            current_min = 9 * 60 + 30  # старт дня в 09:30
            day_stops: list[RouteStopState] = []

            # Берём до 3 точек в день в пределах 19:30
            taken = city_pois[:3]
            by_city[cid] = city_pois[3:]

            for p in taken:
                start_min = max(current_min, p["open_min"])
                if start_min + p["duration_min"] > min(p["close_min"], 20 * 60):
                    continue
                day_stops.append(
                    RouteStopState(
                        poi_id=p["id"],
                        city_id=p["city_id"],
                        city_name=p["city_name"],
                        federal_subject=p["federal_subject"],
                        name=p["name"],
                        arrival_time=f"{start_min // 60:02d}:{start_min % 60:02d}",
                        duration_min=p["duration_min"],
                        cost=p["cost"],
                        is_pinned=p["id"] in pinned_ids,
                    )
                )
                current_min = start_min + p["duration_min"] + 45  # 45 мин на обед/переезд

            if day_stops:
                city_days_counter[cid] = city_days_counter.get(cid, 0) + 1
                schedule.append(
                    DayPlanState(
                        day=day_idx + 1,
                        primary_city=cities_map[cid]["name"],
                        stops=day_stops,
                    )
                )

        selected_cities = [
            CityStaySummary(
                city_id=cid,
                city_name=cities_map[cid]["name"],
                federal_subject=cities_map[cid]["federal_subject"],
                days_visited=days_vis,
                transfer_from_hub_min=cities_map[cid]["transfer_from_hub_min"],
                transfer_from_hub_cost=cities_map[cid]["transfer_from_hub_cost"],
            )
            for cid, days_vis in city_days_counter.items()
        ]

        guide_text = (
            f"Маршрут по направлению «{dest['name']}» ({', '.join(dest['included_subjects'])}). "
            f"За {days_count} дн. вы посетите: {', '.join(c.city_name for c in selected_cities)}."
        )

        return GeneratedRouteDTO(
            destination_id=dest["id"],
            destination_name=dest["name"],
            included_subjects=list(dest["included_subjects"]),
            hub_lat=dest["lat"],
            hub_lon=dest["lon"],
            days_count=days_count,
            remaining_budget=remaining_budget,
            tag_weights=tag_weights,
            selected_cities=selected_cities,
            schedule=schedule,
            guide_text=guide_text,
        )


def get_facade() -> IRoutePlanningFacade:
    try:
        from modules.planning.facade import RoutePlanningFacade
        from modules.planning.internal.orchestrator import TravelRouteOrchestrator
        # Когда internal/* будет готов, здесь подставится боевой оркестратор
        raise ImportError
    except ImportError:
        return SandboxPlanningFacade()


# --- Утилиты вывода в терминал и сохранения состояния ---

def print_header(title: str) -> None:
    print(f"\n{'=' * 72}\n  {title}\n{'=' * 72}")


def print_candidates(candidates: list[DestinationCandidateDTO]) -> None:
    print_header("ШАГ 1: РЕКОМЕНДОВАННЫЕ НАПРАВЛЕНИЯ (ТОП-5)")
    for c in candidates:
        subjects = " + ".join(c.included_subjects)
        print(
            f"[ID: {c.destination_id}] {c.name} ({subjects})\n"
            f"    Хаб: {c.hub_city} ({c.hub_code}) | Дорога туда-обратно: {c.road_cost} ₽ | "
            f"Остаток в сутки: {c.daily_budget_left} ₽ | Балл: {c.match_score}\n"
            f"    Описание: {c.pitch}\n"
        )


def print_route(route: GeneratedRouteDTO) -> None:
    print_header(f"МАРШРУТ: {route.destination_name.upper()} ({route.days_count} ДН.)")
    print(f"Субъекты РФ: {', '.join(route.included_subjects)}")
    print(f"Остаток бюджета на поездку: {route.remaining_budget} ₽\n")

    print("Выбранные города внутри направления:")
    for city in route.selected_cities:
        print(
            f"  • [City ID: {city.city_id}] {city.city_name} ({city.federal_subject}) — "
            f"{city.days_visited} дн., трансфер от хаба: {city.transfer_from_hub_min} мин / {city.transfer_from_hub_cost} ₽"
        )

    print("\nРасписание по дням:")
    for day in route.schedule:
        print(f"\n  --- День {day.day} (Основной город: {day.primary_city}) ---")
        for stop in day.stops:
            pin_mark = " [ЗАКРЕПЛЕНО]" if stop.is_pinned else ""
            print(
                f"    {stop.arrival_time} | [POI ID: {stop.poi_id}] {stop.name} "
                f"({stop.city_name}) — {stop.duration_min} мин, {stop.cost} ₽{pin_mark}"
            )

    if route.guide_text:
        print(f"\nТекст путеводителя:\n  {route.guide_text}\n")


def save_state(data: dict[str, Any]) -> None:
    STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state() -> dict[str, Any]:
    if not STATE_FILE.exists():
        raise FileNotFoundError(
            "Файл состояния .cli_trip_state.json не найден. Сначала выполните команду recommend."
        )
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


# --- Сценарии CLI ---

async def run_interactive(facade: IRoutePlanningFacade) -> None:
    print_header("ИНТЕРАКТИВНЫЙ ТЕСТ МОДУЛЯ ФОРМИРОВАНИЯ МАРШРУТА")
    origin = input("Код города отправления [LED]: ").strip().upper() or "LED"
    transport = input("Транспорт (plane/train/bus) [plane]: ").strip().lower() or "plane"
    budget = int(input("Общий бюджет в рублях [65000]: ").strip() or "65000")
    days = int(input("Количество дней [4]: ").strip() or "4")
    tags_raw = input("Предпочтения через запятую (nature,history,gastro,active,relax) [nature,active]: ").strip()
    selected_tags = [t.strip() for t in tags_raw.split(",") if t.strip()] if tags_raw else ["nature", "active"]
    free_text = input("Свободные пожелания [Хочу горы и активный отдых]: ").strip() or "Хочу горы и активный отдых"

    date_start = date.today() + timedelta(days=30)
    date_end = date_start + timedelta(days=days)
    excluded_ids: list[int] = []

    while True:
        query = DestinationSearchQuery(
            origin_code=origin,
            transport=transport,  # type: ignore[arg-type]
            budget=budget,
            date_start=date_start,
            date_end=date_end,
            selected_tags=selected_tags,
            free_text=free_text,
            exclude_destination_ids=excluded_ids,
        )
        print("\n>>> Отправка DestinationSearchQuery в IRoutePlanningFacade.recommend_destinations:")
        print(query.model_dump_json(indent=2))

        candidates = await facade.recommend_destinations(query)
        print_candidates(candidates)

        choice = input("Введите ID направления для выбора (или 'r' для других вариантов, 'q' для выхода): ").strip().lower()
        if choice == "q":
            return
        if choice == "r":
            excluded_ids.extend(c.destination_id for c in candidates)
            continue

        selected_dest = next((c for c in candidates if str(c.destination_id) == choice), None)
        if not selected_dest:
            print("Неверный ID направления, попробуйте снова.")
            continue
        break

    # Показываем доступные города внутри выбранного направления
    async with db.pool.acquire() as conn:
        cities = await conn.fetch(
            "SELECT id, name, federal_subject FROM cities WHERE destination_id = $1 ORDER BY id;",
            selected_dest.destination_id,
        )
    print("\nДоступные города в выбранном направлении:")
    for c in cities:
        print(f"  [{c['id']}] {c['name']} ({c['federal_subject']})")

    cities_input = input("Введите ID городов через запятую (Enter — выбрать автоматически): ").strip()
    preferred_city_ids = [int(x.strip()) for x in cities_input.split(",") if x.strip()] if cities_input else []

    build_cmd = RouteBuildCommand(
        destination_id=selected_dest.destination_id,
        days_count=days,
        remaining_budget=max(0, budget - selected_dest.road_cost),
        selected_tags=selected_tags,
        free_text=free_text,
        preferred_city_ids=preferred_city_ids,
        generate_guide_text=True,
    )
    print("\n>>> Отправка RouteBuildCommand в IRoutePlanningFacade.build_route:")
    print(build_cmd.model_dump_json(indent=2))

    current_route = await facade.build_route(build_cmd)
    print_route(current_route)

    # Цикл редактирования локаций в маршруте
    while True:
        print("Команды редактирования маршрута:")
        print("  pin <poi_id>      — закрепить точку в маршруте")
        print("  remove <poi_id>   — удалить точку и пересобрать расписание")
        print("  replace <poi_id>  — заменить точку на похожую")
        print("  add <poi_id>      — добавить точку по её ID из БД")
        print("  guide             — перегенерировать текст путеводителя")
        print("  exit              — завершить тест")

        raw_cmd = input("\nКоманда > ").strip().lower()
        if raw_cmd == "exit":
            break

        parts = raw_cmd.split()
        patch_kwargs: dict[str, Any] = {"current_route": current_route}

        if parts[0] == "pin" and len(parts) == 2:
            patch_kwargs["pinned_poi_ids"] = [int(parts[1])]
        elif parts[0] == "remove" and len(parts) == 2:
            patch_kwargs["removed_poi_ids"] = [int(parts[1])]
        elif parts[0] == "replace" and len(parts) == 2:
            patch_kwargs["replace_poi_id"] = int(parts[1])
        elif parts[0] == "add" and len(parts) == 2:
            patch_kwargs["added_poi_ids"] = [int(parts[1])]
        elif parts[0] == "guide":
            patch_kwargs["refresh_guide_text"] = True
        else:
            print("Неизвестная команда.")
            continue

        patch_cmd = RouteLocationsPatchCommand(**patch_kwargs)
        print("\n>>> Отправка RouteLocationsPatchCommand в IRoutePlanningFacade.update_route_locations:")
        print(patch_cmd.model_dump_json(exclude={"current_route"}, indent=2))

        current_route = await facade.update_route_locations(patch_cmd)
        print_route(current_route)


async def handle_cli_args(args: argparse.Namespace, facade: IRoutePlanningFacade) -> None:
    if args.command == "interactive":
        await run_interactive(facade)
        return

    if args.command == "recommend":
        date_start = date.fromisoformat(args.date_start) if args.date_start else date.today() + timedelta(days=30)
        date_end = date_start + timedelta(days=args.days)
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]

        query = DestinationSearchQuery(
            origin_code=args.origin.upper(),
            transport=args.transport,
            budget=args.budget,
            date_start=date_start,
            date_end=date_end,
            selected_tags=tags,
            free_text=args.text,
            exclude_destination_ids=args.exclude or [],
        )
        candidates = await facade.recommend_destinations(query)
        print_candidates(candidates)

        save_state({
            "query": query.model_dump(mode="json"),
            "candidates": [c.model_dump(mode="json") for c in candidates],
            "route": None,
        })
        print(f"Состояние сохранено в {STATE_FILE.name}")

    elif args.command == "build":
        state = load_state()
        query_data = state["query"]
        candidates = [DestinationCandidateDTO.model_validate(c) for c in state["candidates"]]
        chosen = next((c for c in candidates if c.destination_id == args.destination_id), None)
        if not chosen:
            raise ValueError(f"Направление id={args.destination_id} отсутствует в последнем списке кандидатов.")

        days = (date.fromisoformat(query_data["date_end"]) - date.fromisoformat(query_data["date_start"])).days
        cmd = RouteBuildCommand(
            destination_id=chosen.destination_id,
            days_count=max(1, days),
            remaining_budget=max(0, query_data["budget"] - chosen.road_cost),
            selected_tags=query_data["selected_tags"],
            free_text=query_data["free_text"],
            preferred_city_ids=args.cities or [],
            generate_guide_text=True,
        )
        route = await facade.build_route(cmd)
        print_route(route)

        state["route"] = route.model_dump(mode="json")
        save_state(state)

    elif args.command == "modify":
        state = load_state()
        if not state.get("route"):
            raise ValueError("Сначала сформируйте маршрут командой build.")

        current_route = GeneratedRouteDTO.model_validate(state["route"])
        patch = RouteLocationsPatchCommand(
            current_route=current_route,
            pinned_poi_ids=args.pin or [],
            removed_poi_ids=args.remove or [],
            added_poi_ids=args.add or [],
            replace_poi_id=args.replace,
            refresh_guide_text=args.refresh_guide,
        )
        updated_route = await facade.update_route_locations(patch)
        print_route(updated_route)

        state["route"] = updated_route.model_dump(mode="json")
        save_state(state)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CLI-тестер модуля формирования маршрутов (IRoutePlanningFacade)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("interactive", help="Пошаговый интерактивный режим в терминале")

    p_rec = sub.add_parser("recommend", help="Шаг 1: подобрать 5 направлений")
    p_rec.add_argument("--origin", default="LED", help="Код города отправления (LED, MOW)")
    p_rec.add_argument("--transport", default="plane", choices=["plane", "train", "bus"])
    p_rec.add_argument("--budget", type=int, default=65000)
    p_rec.add_argument("--days", type=int, default=4)
    p_rec.add_argument("--date-start", default=None, help="Дата вылета YYYY-MM-DD")
    p_rec.add_argument("--tags", default="nature,active", help="Теги через запятую")
    p_rec.add_argument("--text", default=None, help="Свободные пожелания")
    p_rec.add_argument("--exclude", type=int, nargs="*", help="ID исключаемых направлений")

    p_build = sub.add_parser("build", help="Шаг 2: собрать маршрут по выбранному направлению")
    p_build.add_argument("--destination-id", type=int, required=True, help="ID направления из шага 1")
    p_build.add_argument("--cities", type=int, nargs="*", help="Необязательный список ID городов внутри направления")

    p_mod = sub.add_parser("modify", help="Шаг 3: изменить локации в маршруте")
    p_mod.add_argument("--pin", type=int, nargs="*", help="ID точек для закрепления")
    p_mod.add_argument("--remove", type=int, nargs="*", help="ID точек для удаления")
    p_mod.add_argument("--add", type=int, nargs="*", help="ID точек для добавления")
    p_mod.add_argument("--replace", type=int, default=None, help="ID точки для замены")
    p_mod.add_argument("--refresh-guide", action="store_true", help="Перегенерировать текст гида")

    return parser


async def main() -> None:
    settings = get_settings()
    await db.connect(settings.db_dsn)
    try:
        parser = build_parser()
        args = parser.parse_args()
        facade = get_facade()
        await handle_cli_args(args, facade)
    except PlanningError as exc:
        print(f"\n[ОШИБКА ПЛАНИРОВАНИЯ]: {exc}")
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())