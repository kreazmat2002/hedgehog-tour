export interface GeoPoint {
  lat: number;
  lng: number;
  source: "2gis" | "fallback";
}

const sessionGeoCache = new Map<string, GeoPoint>();
const TWOGIS_API_KEY = import.meta.env.VITE_2GIS_GEOCODER_KEY as string | undefined;

export async function geocodeBy2Gis(addressText: string): Promise<GeoPoint | null> {
  const normalized = addressText.trim().toLowerCase();
  if (!normalized) return null;

  const cached = sessionGeoCache.get(normalized);
  if (cached) return cached;

  if (TWOGIS_API_KEY) {
    try {
      const url = `https://catalog.api.2gis.com/3.0/items/geocode?q=${encodeURIComponent(
        addressText
      )}&fields=items.point&key=${encodeURIComponent(TWOGIS_API_KEY)}`;
      const res = await fetch(url);
      const data = await res.json();
      const pt = data?.result?.items?.[0]?.point;
      if (pt && typeof pt.lat === "number" && typeof pt.lon === "number") {
        const result: GeoPoint = { lat: pt.lat, lng: pt.lon, source: "2gis" };
        sessionGeoCache.set(normalized, result);
        return result;
      }
    } catch {
      // Переходим на запасной вариант, чтобы экран карты не падал
    }
  }

  let fallback: GeoPoint = { lat: 55.7558, lng: 37.6173, source: "fallback" };
  if (normalized.includes("алтай") || normalized.includes("майм") || normalized.includes("чемал") || normalized.includes("акташ")) {
    fallback = { lat: 51.72, lng: 85.95, source: "fallback" };
  } else if (normalized.includes("карел") || normalized.includes("сортавал") || normalized.includes("петрозаводск")) {
    fallback = { lat: 61.78, lng: 34.35, source: "fallback" };
  } else if (normalized.includes("дагестан") || normalized.includes("махачкал") || normalized.includes("дербент")) {
    fallback = { lat: 42.98, lng: 47.5, source: "fallback" };
  }

  sessionGeoCache.set(normalized, fallback);
  return fallback;
}