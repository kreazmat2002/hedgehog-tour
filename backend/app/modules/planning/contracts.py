from datetime import date
from typing import Literal
from pydantic import BaseModel, Field

TransportType = Literal["plane", "train", "bus"]


# --- Исключения на границе модуля planning ---

class PlanningError(Exception):
    """Базовая ошибка модуля формирования маршрута."""


class NoSuitableDestinationsError(PlanningError):
    """Не найдено направлений, проходящих по бюджету, сезону или параметрам."""


class RouteBuildError(PlanningError):
    """Не удалось сформировать валидный маршрут по городам выбранного направления."""


# --- Шаг 1: Запрос на подбор 5 направлений (макрорегионов) ---

class DestinationSearchQuery(BaseModel):
    origin_code: str = Field(..., description="IATA или код станции отправления, например LED или MOW")
    transport: TransportType
    budget: int = Field(..., gt=0, description="Общий бюджет поездки в рублях")
    date_start: date
    date_end: date
    selected_tags: list[str] = Field(default_factory=list)
    free_text: str | None = None
    exclude_destination_ids: list[int] = Field(default_factory=list)


class DestinationCandidateDTO(BaseModel):
    destination_id: int
    name: str
    included_subjects: list[str]
    hub_city: str
    hub_code: str
    road_cost: int
    daily_budget_left: int
    match_score: float
    pitch: str


# --- Шаг 2: Формирование маршрута с выбором городов внутри направления ---

class RouteBuildCommand(BaseModel):
    destination_id: int
    days_count: int = Field(..., ge=1, le=30)
    remaining_budget: int = Field(..., ge=0)
    selected_tags: list[str] = Field(default_factory=list)
    free_text: str | None = None
    preferred_city_ids: list[int] = Field(
        default_factory=list,
        description="Необязательный фильтр конкретных городов внутри направления; если пусто — города выбираются автоматически",
    )
    generate_guide_text: bool = True


class CityStaySummary(BaseModel):
    city_id: int
    city_name: str
    federal_subject: str
    days_visited: int
    transfer_from_hub_min: int
    transfer_from_hub_cost: int


class RouteStopState(BaseModel):
    poi_id: int
    city_id: int
    city_name: str
    federal_subject: str
    name: str
    arrival_time: str
    duration_min: int
    cost: int
    is_pinned: bool = False


class DayPlanState(BaseModel):
    day: int
    primary_city: str
    stops: list[RouteStopState]


class GeneratedRouteDTO(BaseModel):
    destination_id: int
    destination_name: str
    included_subjects: list[str]
    hub_lat: float
    hub_lon: float
    days_count: int
    remaining_budget: int
    tag_weights: dict[str, float]
    selected_cities: list[CityStaySummary]
    schedule: list[DayPlanState]
    guide_text: str | None = None


# --- Шаг 3: Изменение локаций в маршруте ---

class RouteLocationsPatchCommand(BaseModel):
    current_route: GeneratedRouteDTO
    pinned_poi_ids: list[int] = Field(default_factory=list)
    removed_poi_ids: list[int] = Field(default_factory=list)
    added_poi_ids: list[int] = Field(default_factory=list)
    replace_poi_id: int | None = None
    refresh_guide_text: bool = False