import json
import random
from typing import Any
from openai import AsyncOpenAI

from modules.planning.contracts import GeneratedRouteDTO

GUIDE_STYLE_ANGLES = [
    "Сделай акцент на атмосфере локаций, природе и комфортном темпе прогулок.",
    "Сделай акцент на логистике между городами, контрасте впечатлений и лучших точках обзора.",
    "Сделай акцент на практических советах туристу: как распределить силы и на что обратить внимание на месте.",
]


class OpenAICompatibleLLMClient:
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str = "gemini-2.5-flash",
    ) -> None:
        self._model = model
        self._enabled = bool(api_key and api_key != "your_api_key_here")
        self._client = (
            AsyncOpenAI(api_key=api_key, base_url=base_url)
            if self._enabled
            else None
        )

    async def parse_preferences(
        self,
        free_text: str,
        available_tags: list[str],
    ) -> dict[str, Any]:
        if not self._client:
            return self._fallback_parse_preferences(free_text, available_tags)

        system_prompt = (
            "Ты аналитик туристических предпочтений. Извлеки из текста пользователя структурированные параметры "
            "и верни строго валидный JSON без пояснений.\n"
            f"Доступные теги (tag_slug): {json.dumps(available_tags)}.\n"
            "Доступные природные объекты (required_features): [\"mountains\", \"sea\", \"lake\"].\n"
            "Доступные виды транспорта для исключения (excluded_transports): [\"plane\", \"train\", \"bus\"].\n"
            "Формат ответа:\n"
            "{\n"
            "  \"tag_weights\": {\"<tag_slug>\": <число от 0.1 до 1.0>},\n"
            "  \"required_features\": [\"...\"],\n"
            "  \"excluded_tags\": [\"...\"],\n"
            "  \"excluded_transports\": [\"...\"]\n"
            "}"
        )

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                temperature=0.1,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": free_text},
                ],
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception:
            return self._fallback_parse_preferences(free_text, available_tags)

    async def generate_destination_pitches(
        self,
        candidates: list[dict[str, Any]],
        free_text: str | None,
        selected_tags: list[str],
    ) -> dict[int, str]:
        if not self._client:
            return {c["id"]: c["description"] for c in candidates}

        compact_candidates = [
            {
                "id": c["id"],
                "name": c["name"],
                "subjects": c["included_subjects"],
                "hub": c["hub_city_name"],
                "road_cost": c["road_cost"],
                "daily_budget_left": c["daily_budget_left"],
                "base_description": c["description"],
            }
            for c in candidates
        ]

        system_prompt = (
            "Ты эксперт по путешествиям по России. Для каждого направления из списка напиши 2–3 живых, "
            "конкретных предложения: почему это направление подходит под запрос туриста и что его там ждёт. "
            "Не придумывай города, которых нет в описании. Верни JSON вида {\"pitches\": {\"<id>\": \"<текст>\"}}."
        )
        user_payload = {
            "selected_tags": selected_tags,
            "user_wishes": free_text or "Без дополнительных пожеланий",
            "destinations": compact_candidates,
        }

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                temperature=0.75,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
                ],
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content).get("pitches", {})
            return {int(k): str(v) for k, v in parsed.items()}
        except Exception:
            return {c["id"]: c["description"] for c in candidates}

    async def generate_guide_text(self, route: GeneratedRouteDTO) -> str:
        if not self._client:
            cities_str = ", ".join(c.city_name for c in route.selected_cities)
            return (
                f"Маршрут по направлению «{route.destination_name}» ({', '.join(route.included_subjects)}) "
                f"на {route.days_count} дн. В программе: {cities_str}."
            )

        style_hint = random.choice(GUIDE_STYLE_ANGLES)
        system_prompt = (
            "Ты редактор путеводителей по России. На основе переданного JSON-расписания составь связный, "
            "удобный для чтения план путешествия по дням.\n"
            "СТРОГИЕ ПРАВИЛА:\n"
            "1. Используй ТОЛЬКО те города, достопримечательности и время прибытия, которые указаны в JSON.\n"
            "2. Категорически запрещено добавлять новые локации, кафе или музеи от себя.\n"
            f"3. {style_hint}"
        )

        route_summary = route.model_dump(
            exclude={"hub_lat", "hub_lon", "tag_weights", "guide_text"}
        )

        response = await self._client.chat.completions.create(
            model=self._model,
            temperature=0.75,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(route_summary, ensure_ascii=False)},
            ],
        )
        return (response.choices[0].message.content or "").strip()

    @staticmethod
    def _fallback_parse_preferences(
        free_text: str,
        available_tags: list[str],
    ) -> dict[str, Any]:
        text = free_text.lower()
        tag_weights: dict[str, float] = {}
        required_features: list[str] = []
        excluded_tags: list[str] = []
        excluded_transports: list[str] = []

        keyword_map = {
            "nature": ["природ", "лес", "водопад", "пейзаж", "парк", "троп"],
            "active": ["актив", "трек", "поход", "подъём", "горы", "сплав"],
            "relax": ["спокой", "отдых", "терм", "бассейн", "тишин", "пляж"],
            "history": ["истор", "музе", "архитект", "собор", "кремл", "старин"],
            "gastro": ["еда", "кухн", "гастро", "ресторан", "вкусн"],
        }
        for slug, words in keyword_map.items():
            if slug in available_tags and any(w in text for w in words):
                tag_weights[slug] = 0.85

        if "гор" in text:
            required_features.append("mountains")
        if "мор" in text or "пляж" in text:
            required_features.append("sea")
        if "озер" in text or "озёр" in text:
            required_features.append("lake")

        if "без перелёт" in text or "без перелет" in text or "без самол" in text:
            excluded_transports.append("plane")
        if "без музе" in text and "history" in available_tags:
            excluded_tags.append("history")

        return {
            "tag_weights": tag_weights,
            "required_features": required_features,
            "excluded_tags": excluded_tags,
            "excluded_transports": excluded_transports,
        }