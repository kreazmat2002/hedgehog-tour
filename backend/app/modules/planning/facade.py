from typing import Protocol
import asyncpg

from config import Settings
from modules.planning.contracts import (
    DestinationCandidateDTO,
    DestinationSearchQuery,
    GeneratedRouteDTO,
    NoSuitableDestinationsError,
    PlanningError,
    RouteBuildCommand,
    RouteBuildError,
    RouteLocationsPatchCommand,
)
from modules.planning.internal.catalog_repo import PostgresCatalogRepository
from modules.planning.internal.llm_client import OpenAICompatibleLLMClient
from modules.planning.internal.orchestrator import TravelRouteOrchestrator
from modules.planning.internal.solver_ortools import OrToolsRouteSolver
from modules.planning.internal.ticket_client import HybridTicketClient


class IRoutePlanningFacade(Protocol):
    async def recommend_destinations(
        self, query: DestinationSearchQuery
    ) -> list[DestinationCandidateDTO]:
        """Подбирает до 5 направлений (включая объединённые макрорегионы) под параметры пользователя."""
        ...

    async def build_route(self, command: RouteBuildCommand) -> GeneratedRouteDTO:
        """Выбирает оптимальные города внутри направления и строит расписание по дням."""
        ...

    async def update_route_locations(
        self, command: RouteLocationsPatchCommand
    ) -> GeneratedRouteDTO:
        """Пересчитывает расписание при удалении, добавлении, замене или закреплении точек."""
        ...


class RoutePlanningFacade(IRoutePlanningFacade):
    def __init__(self, orchestrator: TravelRouteOrchestrator) -> None:
        self._orchestrator = orchestrator

    async def recommend_destinations(
        self, query: DestinationSearchQuery
    ) -> list[DestinationCandidateDTO]:
        try:
            candidates = await self._orchestrator.recommend_destinations(query)
        except PlanningError:
            raise
        except Exception as exc:
            raise PlanningError(f"Ошибка подбора направлений: {exc}") from exc

        if not candidates:
            raise NoSuitableDestinationsError(
                "Под заданный бюджет, даты и предпочтения не найдено подходящих направлений."
            )
        return candidates

    async def build_route(self, command: RouteBuildCommand) -> GeneratedRouteDTO:
        try:
            route = await self._orchestrator.generate_route(command)
        except PlanningError:
            raise
        except Exception as exc:
            raise RouteBuildError(f"Ошибка формирования маршрута: {exc}") from exc

        if not route.schedule:
            raise RouteBuildError("Не удалось построить расписание посещения для выбранного направления.")
        return route

    async def update_route_locations(
        self, command: RouteLocationsPatchCommand
    ) -> GeneratedRouteDTO:
        try:
            return await self._orchestrator.modify_route(command)
        except PlanningError:
            raise
        except Exception as exc:
            raise RouteBuildError(f"Ошибка обновления локаций маршрута: {exc}") from exc


def create_planning_facade(pool: asyncpg.Pool, settings: Settings) -> IRoutePlanningFacade:
    """
    Точка сборки модуля planning для REST API (main.py) и CLI-тестера.
    Скрывает внутренние реализации (БД, LLM, билеты, OR-Tools) от вызывающих модулей.
    """
    catalog_repo = PostgresCatalogRepository(pool=pool)
    ticket_client = HybridTicketClient(
        mode=settings.ticket_provider_mode,
        api_key=settings.ticket_api_key,
        base_url=settings.ticket_api_base_url,
    )
    llm_client = OpenAICompatibleLLMClient(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        model=settings.llm_model,
    )
    solver = OrToolsRouteSolver()

    orchestrator = TravelRouteOrchestrator(
        catalog_repo=catalog_repo,
        ticket_client=ticket_client,
        llm_client=llm_client,
        solver=solver,
    )
    return RoutePlanningFacade(orchestrator=orchestrator)