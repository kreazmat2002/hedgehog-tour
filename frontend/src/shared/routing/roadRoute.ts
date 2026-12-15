export type LngLat = [number, number];

export interface RoadRouteResult {
  coordinates: LngLat[];
  distanceKm: number;
  durationMin: number;
  source: "osrm" | "direct";
}

const SESSION_CACHE_KEY = "ezhtur_road_route_v1";
const memoryCache = new Map<string, RoadRouteResult>();
const inflightRequests = new Map<string, Promise<RoadRouteResult | null>>();

function readSessionCache(): Record<string, RoadRouteResult> {
  try {
    const raw = window.sessionStorage.getItem(SESSION_CACHE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : {};
  } catch {
    return {};
  }
}

function loadFromCache(key: string): RoadRouteResult | null {
  const fromMemory = memoryCache.get(key);
  if (fromMemory) return fromMemory;
  const stored = readSessionCache()[key];
  if (
    stored &&
    Array.isArray(stored.coordinates) &&
    stored.coordinates.length > 1 &&
    typeof stored.distanceKm === "number" &&
    typeof stored.durationMin === "number" &&
    (stored.source === "osrm" || stored.source === "direct")
  ) {
    memoryCache.set(key, stored);
    return stored;
  }
  return null;
}

function saveToCache(key: string, value: RoadRouteResult): void {
  memoryCache.set(key, value);
  try {
    const all = readSessionCache();
    all[key] = value;
    // Не раздуваем sessionStorage: маршрутов в рамках сессии обычно единицы.
    const keys = Object.keys(all);
    if (keys.length > 12) {
      for (const oldKey of keys.slice(0, keys.length - 12)) {
        delete all[oldKey];
      }
    }
    window.sessionStorage.setItem(SESSION_CACHE_KEY, JSON.stringify(all));
  } catch {
    // Если хранилище недоступно, остаётся кэш в памяти.
  }
}

function haversineKm(a: LngLat, b: LngLat): number {
  const toRad = (v: number) => (v * Math.PI) / 180;
  const dLat = toRad(b[1] - a[1]);
  const dLon = toRad(b[0] - a[0]);
  const lat1 = toRad(a[1]);
  const lat2 = toRad(b[1]);
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
}

// Упрощение геометрии (Дуглас — Пекер), чтобы не тащить в DOM десятки тысяч
// промежуточных точек OSRM, сохраняя изгибы реальных дорог.
function simplifyLine(points: LngLat[], tolerance: number): LngLat[] {
  if (points.length < 3) return points.slice();
  const sqTol = tolerance * tolerance;
  const keep = new Array<boolean>(points.length).fill(false);
  keep[0] = true;
  keep[points.length - 1] = true;
  const stack: Array<[number, number]> = [[0, points.length - 1]];

  while (stack.length > 0) {
    const [start, end] = stack.pop() as [number, number];
    if (end <= start + 1) continue;
    const [ax, ay] = points[start];
    const [bx, by] = points[end];
    const dx = bx - ax;
    const dy = by - ay;
    const den = dx * dx + dy * dy;
    let maxDist = -1;
    let maxIdx = -1;

    for (let i = start + 1; i < end; i++) {
      const [px, py] = points[i];
      let dist: number;
      if (den === 0) {
        dist = (px - ax) * (px - ax) + (py - ay) * (py - ay);
      } else {
        const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / den));
        const qx = ax + t * dx;
        const qy = ay + t * dy;
        dist = (px - qx) * (px - qx) + (py - qy) * (py - qy);
      }
      if (dist > maxDist) {
        maxDist = dist;
        maxIdx = i;
      }
    }

    if (maxIdx !== -1 && maxDist > sqTol) {
      keep[maxIdx] = true;
      stack.push([start, maxIdx]);
      stack.push([maxIdx, end]);
    }
  }

  return points.filter((_, idx) => keep[idx]);
}

function buildDirectRoute(points: LngLat[]): RoadRouteResult {
  let distanceKm = 0;
  for (let i = 1; i < points.length; i++) {
    distanceKm += haversineKm(points[i - 1], points[i]);
  }
  return {
    coordinates: points.slice(),
    distanceKm,
    // Средняя скорость для запасной прямой оценки.
    durationMin: Math.round((distanceKm / 65) * 60),
    source: "direct",
  };
}

/**
 * Прокладывает автомобильный маршрут по реальной дорожной сети через OSRM.
 * Результат кэшируется в памяти и sessionStorage на время сессии браузера.
 */
export async function buildRoadRoute(points: LngLat[]): Promise<RoadRouteResult | null> {
  const valid = points.filter(
    (p) =>
      Array.isArray(p) &&
      p.length === 2 &&
      Number.isFinite(p[0]) &&
      Number.isFinite(p[1])
  );
  if (valid.length < 2) {
    return valid.length === 1 ? buildDirectRoute(valid) : null;
  }

  const key = valid.map(([lon, lat]) => `${lon.toFixed(5)},${lat.toFixed(5)}`).join(";");
  const cached = loadFromCache(key);
  if (cached) return cached;

  const pending = inflightRequests.get(key);
  if (pending) return pending;

  const request = (async (): Promise<RoadRouteResult | null> => {
    try {
      const coordString = valid
        .map(([lon, lat]) => `${lon.toFixed(6)},${lat.toFixed(6)}`)
        .join(";");
      const url = `https://router.project-osrm.org/route/v1/driving/${coordString}?overview=full&geometries=geojson&steps=false`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        const route = data?.routes?.[0];
        const rawCoords = route?.geometry?.coordinates;
        if (
          data?.code === "Ok" &&
          Array.isArray(rawCoords) &&
          rawCoords.length > 1 &&
          typeof route.distance === "number" &&
          typeof route.duration === "number"
        ) {
          const coords = rawCoords
            .filter(
              (c: unknown): c is LngLat =>
                Array.isArray(c) &&
                c.length >= 2 &&
                Number.isFinite(Number(c[0])) &&
                Number.isFinite(Number(c[1]))
            )
            .map((c: LngLat) => [Number(c[0]), Number(c[1])] as LngLat);

          const result: RoadRouteResult = {
            coordinates: simplifyLine(coords, 0.0005),
            distanceKm: route.distance / 1000,
            durationMin: route.duration / 60,
            source: "osrm",
          };
          saveToCache(key, result);
          return result;
        }
      }
    } catch {
      // Ниже вернём запасную прямую, чтобы карта не осталась пустой.
    }

    const fallback = buildDirectRoute(valid);
    saveToCache(key, fallback);
    return fallback;
  })().finally(() => {
    inflightRequests.delete(key);
  });

  inflightRequests.set(key, request);
  return request;
}
