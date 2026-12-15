import math
from collections import Counter
from typing import Any
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from modules.planning.contracts import DayPlanState, RouteStopState


class OrToolsRouteSolver:
    def __init__(
        self,
        day_start_min: int = 9 * 60 + 30,  # старт прогулок в 09:30
        day_end_min: int = 20 * 60 + 30,   # завершение дня в 20:30
        solve_time_limit_sec: int = 2,
    ) -> None:
        self._day_start = day_start_min
        self._day_end = day_end_min
        self._time_limit = solve_time_limit_sec

    def solve(
        self,
        hub_lat: float,
        hub_lon: float,
        cities: list[dict[str, Any]],
        pois: list[dict[str, Any]],
        days_count: int,
        daily_budget_limit: int,
    ) -> list[DayPlanState]:
        if not pois or days_count <= 0:
            return []

        # Индекс 0 — виртуальная база/отель (координаты хаба направления)
        nodes: list[dict[str, Any]] = [
            {
                "id": 0,
                "city_id": 0,
                "city_name": "Hub",
                "federal_subject": "",
                "name": "Start/End",
                "lat": hub_lat,
                "lon": hub_lon,
                "duration_min": 0,
                "open_min": self._day_start,
                "close_min": self._day_end,
                "cost": 0,
                "score": 0.0,
                "is_pinned": False,
            }
        ] + pois

        n = len(nodes)
        time_matrix = self._build_time_matrix(nodes)

        manager = pywrapcp.RoutingIndexManager(n, days_count, 0)
        routing = pywrapcp.RoutingModel(manager)

        # Стоимость дуги = время в пути (с учётом межгорода) + длительность осмотра точки
        def transit_time_callback(from_index: int, to_index: int) -> int:
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return time_matrix[from_node][to_node] + int(nodes[from_node]["duration_min"])

        transit_cb_idx = routing.RegisterTransitCallback(transit_time_callback)
        routing.SetArcCostEvaluatorOfAllVehicles(transit_cb_idx)

        routing.AddDimension(
            transit_cb_idx,
            180,             # допустимое ожидание открытия локации (до 3 часов)
            self._day_end,   # верхний предел времени суток в минутах
            False,
            "Time",
        )
        time_dimension = routing.GetDimensionOrDie("Time")

        for day_idx in range(days_count):
            start_idx = routing.Start(day_idx)
            end_idx = routing.End(day_idx)
            time_dimension.CumulVar(start_idx).SetRange(self._day_start, self._day_start + 90)
            time_dimension.CumulVar(end_idx).SetRange(self._day_start, self._day_end)

        # Ограничение дневного бюджета на входные билеты / активности (если задан)
        if daily_budget_limit > 0:
            def cost_callback(from_index: int, _to_index: int) -> int:
                from_node = manager.IndexToNode(from_index)
                return int(nodes[from_node].get("cost", 0))

            cost_cb_idx = routing.RegisterTransitCallback(cost_callback)
            routing.AddDimension(
                cost_cb_idx,
                0,
                daily_budget_limit,
                True,
                "DailyCost",
            )

        # Временные окна и штрафы за пропуск каждой точки
        for node_idx in range(1, n):
            index = manager.NodeToIndex(node_idx)
            poi = nodes[node_idx]
            duration = int(poi["duration_min"])
            open_min = max(self._day_start, int(poi["open_min"]))
            close_min = min(self._day_end, int(poi["close_min"]))
            latest_arrival = max(open_min, close_min - duration)

            if open_min <= latest_arrival:
                time_dimension.CumulVar(index).SetRange(open_min, latest_arrival)
            else:
                time_dimension.CumulVar(index).SetRange(self._day_start, self._day_end)

            # Закреплённые точки получают сверхвысокий штраф, чтобы солвер не выбросил их из плана
            if poi.get("is_pinned"):
                penalty = 1_000_000
            else:
                penalty = int(max(150, float(poi.get("score", 0.5)) * 1200))

            routing.AddDisjunction([index], penalty)

        search_params = pywrapcp.DefaultRoutingSearchParameters()
        search_params.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
        )
        search_params.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )
        search_params.time_limit.seconds = self._time_limit

        solution = routing.SolveWithParameters(search_params)
        if not solution:
            return self._fallback_greedy_schedule(pois, days_count)

        schedule: list[DayPlanState] = []
        for day_idx in range(days_count):
            index = routing.Start(day_idx)
            stops: list[RouteStopState] = []

            while not routing.IsEnd(index):
                node_idx = manager.IndexToNode(index)
                if node_idx != 0:
                    arrival_min = solution.Value(time_dimension.CumulVar(index))
                    poi = nodes[node_idx]
                    stops.append(
                        RouteStopState(
                            poi_id=poi["id"],
                            city_id=poi["city_id"],
                            city_name=poi["city_name"],
                            federal_subject=poi["federal_subject"],
                            name=poi["name"],
                            arrival_time=f"{arrival_min // 60:02d}:{arrival_min % 60:02d}",
                            duration_min=int(poi["duration_min"]),
                            cost=int(poi["cost"]),
                            is_pinned=bool(poi.get("is_pinned", False)),
                        )
                    )
                index = solution.Value(routing.NextVar(index))

            if stops:
                primary_city = Counter(s.city_name for s in stops).most_common(1)[0][0]
                schedule.append(
                    DayPlanState(
                        day=day_idx + 1,
                        primary_city=primary_city,
                        stops=stops,
                    )
                )

        return schedule or self._fallback_greedy_schedule(pois, days_count)

    def _build_time_matrix(self, nodes: list[dict[str, Any]]) -> list[list[int]]:
        n = len(nodes)
        matrix = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                if i == 0 or j == 0:
                    # Выезд из хаба в любой город направления в начале/конце дня не блокирует день
                    matrix[i][j] = 15
                    continue

                dist_km = self._haversine_km(
                    nodes[i]["lat"], nodes[i]["lon"], nodes[j]["lat"], nodes[j]["lon"]
                )
                same_city = nodes[i]["city_id"] == nodes[j]["city_id"]
                if same_city:
                    # Внутри города: средняя скорость 25 км/ч + 15 мин буфер
                    matrix[i][j] = int(round((dist_km * 1.3 / 25.0) * 60 + 15))
                else:
                    # Между городами: трасса 65 км/ч + 35 мин штраф, чтобы избегать хаотичных переездов
                    matrix[i][j] = int(round((dist_km * 1.25 / 65.0) * 60 + 35))
        return matrix

    def _fallback_greedy_schedule(
        self,
        pois: list[dict[str, Any]],
        days_count: int,
    ) -> list[DayPlanState]:
        """Резервная сборка расписания по городам, если OR-Tools не уложился в ограничения."""
        ordered = sorted(
            pois,
            key=lambda p: (1 if p.get("is_pinned") else 0, float(p.get("score", 0.5))),
            reverse=True,
        )
        by_city: dict[int, list[dict[str, Any]]] = {}
        for p in ordered:
            by_city.setdefault(p["city_id"], []).append(p)

        city_ids = list(by_city.keys())
        schedule: list[DayPlanState] = []

        for day_idx in range(days_count):
            if not city_ids:
                break
            cid = city_ids[day_idx % len(city_ids)]
            bucket = by_city[cid][:3]
            by_city[cid] = by_city[cid][3:]

            current_min = self._day_start
            stops: list[RouteStopState] = []
            for p in bucket:
                start_min = max(current_min, int(p["open_min"]))
                if start_min + int(p["duration_min"]) > self._day_end:
                    continue
                stops.append(
                    RouteStopState(
                        poi_id=p["id"],
                        city_id=p["city_id"],
                        city_name=p["city_name"],
                        federal_subject=p["federal_subject"],
                        name=p["name"],
                        arrival_time=f"{start_min // 60:02d}:{start_min % 60:02d}",
                        duration_min=int(p["duration_min"]),
                        cost=int(p["cost"]),
                        is_pinned=bool(p.get("is_pinned", False)),
                    )
                )
                current_min = start_min + int(p["duration_min"]) + 40

            if stops:
                schedule.append(
                    DayPlanState(
                        day=day_idx + 1,
                        primary_city=stops[0].city_name,
                        stops=stops,
                    )
                )
        return schedule

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))