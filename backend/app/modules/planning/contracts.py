from typing import Dict, List, Optional
from pydantic import BaseModel


class SearchParamsDTO(BaseModel):
    departure_city: str
    start_date: str
    end_date: str
    budget: float
    transport_type: str
    preferences: Dict[str, List[str]] = {}
    free_text_wishes: str = ""


class RegionCardDTO(BaseModel):
    id: str
    name: str
    summary: str
    tags: List[str]
    recommended_budget: float
    matched_count: int


class CityRouteOptionDTO(BaseModel):
    id: str
    region_id: str
    title: str
    cities_chain: List[str]
    summary: str
    estimated_days: int
    estimated_cost: float


class ActivityItemDTO(BaseModel):
    activity_id: Optional[str] = None
    location_id: Optional[str] = None
    order_index: int
    start_time: str
    end_time: str
    duration_minutes: int
    cost: float
    title: str
    address: str
    is_replaced: bool = False


class TripDayDTO(BaseModel):
    day_id: Optional[str] = None
    day_number: int
    day_date: str
    summary: str
    activities: List[ActivityItemDTO]


class DetailedTripDTO(BaseModel):
    trip_id: Optional[str] = None
    title: str
    region_id: Optional[str] = None
    region_name: str
    departure_city: str
    start_date: str
    end_date: str
    days_count: int
    budget: float
    total_cost: float
    transport_type: str
    days: List[TripDayDTO]