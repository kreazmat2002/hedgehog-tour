export interface GeoPoint {
  lat: number;
  lng: number;
  source: "2gis" | "fallback";
}

export interface FallbackPoint {
  lat: number;
  lng: number;
}

/**
 * Кэш геокодирования на время сессии браузера.
 * В БД координаты не сохраняем (это запрещено условиями использования API 2ГИС):
 * храним только полные адреса, а результат геокодера — в памяти и sessionStorage.
 * Благодаря этому при повторном открытии вкладки «Карта» и переключении
 * между днями запросы к геокодеру не повторяются.
 */
const SESSION_CACHE_KEY = "ezhtur_2gis_geocache_v2";
const sessionGeoCache = new Map<string, GeoPoint>();
// Дедупликация одновременных запросов по одному и тому же адресу
// (например, выезд и возвращение в один город или повтор локации в разные дни).
const inflightRequests = new Map<string, Promise<GeoPoint | null>>();

function loadSessionCache(): void {
  try {
    const raw = window.sessionStorage.getItem(SESSION_CACHE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw) as Record<string, GeoPoint>;
    if (!parsed || typeof parsed !== "object") return;
    Object.entries(parsed).forEach(([key, value]) => {
      if (
        value &&
        typeof value.lat === "number" &&
        typeof value.lng === "number" &&
        (value.source === "2gis" || value.source === "fallback") &&
        Number.isFinite(value.lat) &&
        Number.isFinite(value.lng)
      ) {
        sessionGeoCache.set(key, value);
      }
    });
  } catch {
    // sessionStorage может быть недоступен (приватный режим/политики браузера)
  }
}

function persistSessionCache(): void {
  try {
    const obj: Record<string, GeoPoint> = {};
    sessionGeoCache.forEach((value, key) => {
      obj[key] = value;
    });
    window.sessionStorage.setItem(SESSION_CACHE_KEY, JSON.stringify(obj));
  } catch {
    // Игнорируем ошибки переполнения/недоступности хранилища
  }
}

loadSessionCache();

const TWOGIS_API_KEY = ((import.meta.env.VITE_2GIS_GEOCODER_KEY ||
  import.meta.env.VITE_2GIS_API_KEY ||
  "") as string).trim();

// Запасные координаты по названиям городов из БД — используются только если
// сервис геокодирования временно недоступен или адрес не удалось закодировать.
const CITY_FALLBACKS: Array<{ pattern: RegExp; lat: number; lng: number }> = [
  { pattern: /славгород/i, lat: 52.996879, lng: 78.645616 },
  { pattern: /барнаул/i, lat: 53.3548, lng: 83.7698 },
  { pattern: /майм/i, lat: 51.982474, lng: 85.870667 },
  { pattern: /чемал/i, lat: 51.422231, lng: 85.984878 },
  { pattern: /акташ/i, lat: 50.312532, lng: 87.600558 },
  { pattern: /петрозаводск/i, lat: 61.784779, lng: 34.346615 },
  { pattern: /сортавал/i, lat: 61.703168, lng: 30.686889 },
  { pattern: /дербент/i, lat: 42.063977, lng: 48.29643 },
  { pattern: /москва/i, lat: 55.7558, lng: 37.6173 },
  { pattern: /санкт-петербург/i, lat: 59.9343, lng: 30.3351 },
  { pattern: /новосибирск/i, lat: 55.0084, lng: 82.9357 },
];

function lookupCityFallback(text: string): GeoPoint | null {
  const found = CITY_FALLBACKS.find((c) => c.pattern.test(text));
  if (!found) return null;
  return { lat: found.lat, lng: found.lng, source: "fallback" };
}

function saveToCache(key: string, point: GeoPoint): void {
  sessionGeoCache.set(key, point);
  persistSessionCache();
}

/**
 * Геокодирование полного адреса через 2ГИС Geocoder API.
 * Результат кэшируется на сессию (повторные открытия карты не тратят запросы).
 * Если ключ не задан или сервис недоступен, используется запасная точка
 * (координаты города из БД/справочника), чтобы карта всё равно строилась.
 */
export async function geocodeBy2Gis(
  addressText: string,
  fallback?: FallbackPoint | null,
  options?: { signal?: AbortSignal }
): Promise<GeoPoint | null> {
  const queryText = (addressText || "").trim();
  const normalized = queryText.toLowerCase();
  if (!normalized) return null;

  const cached = sessionGeoCache.get(normalized);
  if (cached) return cached;

  const pending = inflightRequests.get(normalized);
  if (pending) return pending;

  const request = (async (): Promise<GeoPoint | null> => {
    if (TWOGIS_API_KEY) {
      try {
        const url = `https://catalog.api.2gis.com/3.0/items/geocode?q=${encodeURIComponent(
          queryText
        )}&fields=items.point&key=${encodeURIComponent(TWOGIS_API_KEY)}`;
        const res = await fetch(url, { signal: options?.signal });
        if (res.ok) {
          const data = await res.json();
          const pt = data?.result?.items?.[0]?.point;
          if (pt && typeof pt.lat === "number" && typeof pt.lon === "number") {
            const result: GeoPoint = { lat: pt.lat, lng: pt.lon, source: "2gis" };
            saveToCache(normalized, result);
            return result;
          }
        }
      } catch {
        if (options?.signal?.aborted) return null;
        // Переходим на запасной вариант, чтобы экран карты не падал
      }
    }

    let result: GeoPoint | null = null;
    if (fallback && Number.isFinite(fallback.lat) && Number.isFinite(fallback.lng)) {
      result = { lat: fallback.lat, lng: fallback.lng, source: "fallback" };
    } else {
      result = lookupCityFallback(queryText);
    }

    if (result) saveToCache(normalized, result);
    return result;
  })().finally(() => {
    inflightRequests.delete(normalized);
  });

  inflightRequests.set(normalized, request);
  return request;
}
