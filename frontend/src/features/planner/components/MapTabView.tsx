import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { load } from "@2gis/mapgl";
import type { HtmlMarker, Map as MapGLMap, Polyline } from "@2gis/mapgl/types";
import { geocodeBy2Gis, GeoPoint } from "../../../shared/geocoding/twoGisGeocoder";
import { buildRoadRoute, RoadRouteResult } from "../../../shared/routing/roadRoute";
import { DayPlan, StopItem } from "./DayEditorPanel";

interface MapTabViewProps {
  days: DayPlan[];
  activeDayNumber?: number;
}

type MapGLAPI = Awaited<ReturnType<typeof load>>;

interface RouteMapPoint {
  seq: number;
  dayNumber: number;
  title: string;
  address: string;
  startTime: string;
  duration: number;
  cost: number;
  kind: string;
  point: GeoPoint | null;
}

const MAP_KEY = (import.meta.env.VITE_2GIS_GEOCODER_KEY as string | undefined) || "";

interface PopupPosition {
  left: number;
  top: number;
  placement: "top" | "bottom";
  arrowX: number | null;
}

const KIND_LABELS: Record<string, string> = {
  departure: "Выезд",
  return: "Возвращение",
  hotel: "Отель",
  location: "Локация",
};

const KIND_ICONS: Record<string, string> = {
  departure: "🚗",
  return: "🏠",
  hotel: "🏨",
  location: "📍",
};

function detectKind(stop: StopItem): string {
  const raw = (stop.stop_kind || "").toLowerCase();
  if (
    raw === "departure" ||
    raw === "return" ||
    raw === "transfer" ||
    raw === "hotel" ||
    raw === "location"
  ) {
    return raw;
  }
  const t = (stop.title || "").toLowerCase();
  if (t.startsWith("выезд")) return "departure";
  if (t.startsWith("возвращение")) return "return";
  if (t.startsWith("переезд") || t.startsWith("трансфер")) return "transfer";
  if (t.startsWith("заселение") || t.startsWith("размещение") || t.startsWith("проживание")) {
    return "hotel";
  }
  return "location";
}

function kindLabel(kind: string): string {
  return KIND_LABELS[kind] || "Локация";
}

function kindIcon(kind: string): string {
  return KIND_ICONS[kind] || "📍";
}

function formatRouteDuration(minutes: number): string {
  const total = Math.max(0, Math.round(minutes));
  const hours = Math.floor(total / 60);
  const mins = total % 60;
  if (hours && mins) return `${hours} ч ${mins} мин`;
  if (hours) return `${hours} ч`;
  return `${mins} мин`;
}

export const MapTabView: React.FC<MapTabViewProps> = ({ days }) => {
  const [points, setPoints] = useState<RouteMapPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [route, setRoute] = useState<RoadRouteResult | null>(null);
  const [routing, setRouting] = useState(false);
  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [selected, setSelected] = useState<RouteMapPoint | null>(null);
  const [popupPos, setPopupPos] = useState<PopupPosition | null>(null);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const infoCardRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapGLMap | null>(null);
  const mapglRef = useRef<MapGLAPI | null>(null);
  const markersRef = useRef<HtmlMarker[]>([]);
  const markerElsRef = useRef<Record<number, HTMLButtonElement>>({});
  const polylinesRef = useRef<Polyline[]>([]);

  // 1. Геокодируем адреса точек маршрута через 2ГИС (с кэшем в сессии).
  useEffect(() => {
    let active = true;
    setLoading(true);
    setRoute(null);
    setSelected(null);

    // На карте показываем только значимые точки: выезд, локации, отели и возвращение.
    // Промежуточные «Переезды» не выводим — их заменяет дорожная линия маршрута.
    const flat = days.flatMap((d) =>
      d.stops
        .map((s) => ({ stop: s, kind: detectKind(s), dayNumber: d.day_number }))
        .filter(({ kind }) => kind !== "transfer")
        .map(({ stop, kind, dayNumber }) => ({
          dayNumber,
          title: stop.title,
          address: stop.address_text,
          startTime: stop.start_time,
          duration: stop.visit_duration_minutes,
          cost: stop.visit_cost,
          kind,
          fallback:
            typeof stop.latitude === "number" && typeof stop.longitude === "number"
              ? { lat: stop.latitude, lng: stop.longitude }
              : null,
        }))
    );

    Promise.all(
      flat.map(async (item) => {
        const point = await geocodeBy2Gis(item.address, item.fallback);
        return {
          dayNumber: item.dayNumber,
          title: item.title,
          address: item.address,
          startTime: item.startTime,
          duration: item.duration,
          cost: item.cost,
          kind: item.kind,
          point,
        };
      })
    ).then((res) => {
      if (active) {
        setPoints(res.map((p, idx) => ({ ...p, seq: idx + 1 })));
        setLoading(false);
      }
    });

    return () => {
      active = false;
    };
  }, [days]);

  // 2. Прокладываем автомобильный маршрут по реальным дорогам между точками.
  useEffect(() => {
    if (loading) return;
    const valid = points.filter(
      (p): p is RouteMapPoint & { point: GeoPoint } => p.point !== null
    );
    if (valid.length < 2) {
      setRoute(null);
      setRouting(false);
      return;
    }

    let active = true;
    setRouting(true);
    setRoute(null);
    buildRoadRoute(valid.map((p) => [p.point.lng, p.point.lat]))
      .then((res) => {
        if (!active) return;
        setRoute(res);
        setRouting(false);
      })
      .catch(() => {
        if (!active) return;
        setRouting(false);
      });

    return () => {
      active = false;
    };
  }, [points, loading]);

  // 3. Инициализируем карту 2ГИС MapGL (векторная карта, глубокий зум).
  useEffect(() => {
    if (loading || !containerRef.current) return;
    let cancelled = false;
    setMapError(null);
    setMapReady(false);

    load("https://mapgl.2gis.com/api/js/v1")
      .then((mapgl) => {
        if (cancelled || !containerRef.current) return;
        const map = new mapgl.Map(containerRef.current, {
          key: MAP_KEY,
          // Подписи карты 2ГИС на русском на всех масштабах, а не только при приближении.
          lang: "ru",
          center: [86.0, 51.4],
          zoom: 5,
          minZoom: 2,
          maxZoom: 19,
          zoomControl: "topRight",
          scaleControl: "bottomLeft",
          disableRotationByUserInteraction: false,
        });
        mapRef.current = map;
        mapglRef.current = mapgl;
        setMapReady(true);
      })
      .catch(() => {
        if (!cancelled) {
          setMapError("Не удалось загрузить карту 2ГИС. Проверьте подключение к интернету.");
        }
      });

    return () => {
      cancelled = true;
      for (const marker of markersRef.current) {
        try {
          marker.destroy();
        } catch {
          // карта уже уничтожена
        }
      }
      markersRef.current = [];
      for (const line of polylinesRef.current) {
        try {
          line.destroy();
        } catch {
          // карта уже уничтожена
        }
      }
      polylinesRef.current = [];
      if (mapRef.current) {
        try {
          mapRef.current.destroy();
        } catch {
          // ignore
        }
        mapRef.current = null;
      }
      mapglRef.current = null;
      setMapReady(false);
    };
  }, [loading]);

  // 4. Маркеры точек и разведение перекрывающихся номеров.
  useEffect(() => {
    const map = mapRef.current;
    const mapgl = mapglRef.current;
    if (!mapReady || !map || !mapgl) return;

    for (const marker of markersRef.current) {
      try {
        marker.destroy();
      } catch {
        // ignore
      }
    }
    markersRef.current = [];
    markerElsRef.current = {};

    const valid = points.filter(
      (p): p is RouteMapPoint & { point: GeoPoint } => p.point !== null
    );
    if (valid.length === 0) return;

    const ICON_SIZE = 26;

    const entries = valid.map((p) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = `route-marker route-marker-${p.kind} map-marker-btn`;
      el.textContent = String(p.seq);
      el.title = `${kindLabel(p.kind)}: ${p.title}`;
      el.setAttribute("aria-label", `Точка ${p.seq}: ${p.title}`);
      el.addEventListener("click", (event) => {
        event.stopPropagation();
        setSelected(p);
      });

      const marker = new mapgl.HtmlMarker(map, {
        coordinates: [p.point.lng, p.point.lat],
        html: el,
        anchor: [ICON_SIZE / 2, ICON_SIZE / 2],
        interactive: true,
        preventMapInteractions: true,
        zIndex: 100 + p.seq,
      });
      return { marker, p, el };
    });
    markersRef.current = entries.map((e) => e.marker);
    const elMap = entries.reduce<Record<number, HTMLButtonElement>>(
      (acc, entry) => {
        acc[entry.p.seq] = entry.el;
        return acc;
      },
      {}
    );
    const elMapRef = elMap;
    markerElsRef.current = elMap;

    const MIN_DIST = 30;
    let rafId = 0;
    let settleTimer = 0;

    const layoutMarkers = () => {
      if (mapRef.current !== map) return;
      try {
        const bases = entries.map(({ p }) =>
          map.project([p.point.lng, p.point.lat])
        );
        const offsets = entries.map(() => ({ x: 0, y: 0 }));

        for (let iter = 0; iter < 80; iter++) {
          let moved = false;
          for (let i = 0; i < entries.length; i++) {
            for (let j = i + 1; j < entries.length; j++) {
              let dx = bases[i][0] + offsets[i].x - (bases[j][0] + offsets[j].x);
              let dy = bases[i][1] + offsets[i].y - (bases[j][1] + offsets[j].y);
              let dist = Math.hypot(dx, dy);
              if (dist >= MIN_DIST) continue;
              moved = true;
              if (dist < 0.001) {
                const angle = (i * 2.399 + j * 1.731) % (2 * Math.PI);
                dx = Math.cos(angle) * MIN_DIST;
                dy = Math.sin(angle) * MIN_DIST;
                dist = MIN_DIST;
              }
              const push = (MIN_DIST - dist) / 2 + 0.3;
              const ux = dx / dist;
              const uy = dy / dist;
              offsets[i].x += ux * push;
              offsets[i].y += uy * push;
              offsets[j].x -= ux * push;
              offsets[j].y -= uy * push;
            }
          }
          if (!moved) break;
        }

        entries.forEach(({ marker }, idx) => {
          marker.setAnchor([
            ICON_SIZE / 2 - offsets[idx].x,
            ICON_SIZE / 2 - offsets[idx].y,
          ]);
        });
      } catch {
        // map может быть ещё не готов к проекции
      }
    };

    const scheduleLayout = () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      rafId = window.requestAnimationFrame(() => {
        rafId = 0;
        layoutMarkers();
      });
    };

    map.on("zoomend", scheduleLayout);
    map.on("moveend", scheduleLayout);
    settleTimer = window.setTimeout(scheduleLayout, 350);

    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      if (settleTimer) window.clearTimeout(settleTimer);
      map.off("zoomend", scheduleLayout);
      map.off("moveend", scheduleLayout);
      for (const entry of entries) {
        try {
          entry.marker.destroy();
        } catch {
          // ignore
        }
      }
      markersRef.current = markersRef.current.filter(
        (m) => !entries.some((e) => e.marker === m)
      );
      if (markerElsRef.current === elMapRef) {
        markerElsRef.current = {};
      }
    };
  }, [points, mapReady]);

  // 5. Дорога по маршруту, вписывание всех точек и обновление при смене маршрута.
  useEffect(() => {
    const map = mapRef.current;
    const mapgl = mapglRef.current;
    if (!mapReady || !map || !mapgl) return;

    for (const line of polylinesRef.current) {
      try {
        line.destroy();
      } catch {
        // ignore
      }
    }
    polylinesRef.current = [];

    const valid = points.filter(
      (p): p is RouteMapPoint & { point: GeoPoint } => p.point !== null
    );
    if (valid.length === 0) return;

    if (route && route.coordinates.length > 1) {
      // Белая подложка + зелёно-бирюзовая линия, как на примере интерфейса.
      const outline = new mapgl.Polyline(map, {
        coordinates: route.coordinates,
        color: "#ffffff",
        width: 8,
        zIndex: 20,
        interactive: false,
      });
      const line = new mapgl.Polyline(map, {
        coordinates: route.coordinates,
        color: "#27ae7a",
        width: 4.5,
        zIndex: 21,
        interactive: false,
      });
      polylinesRef.current = [outline, line];
    }

    const fitSource =
      route && route.coordinates.length > 1
        ? route.coordinates
        : valid.map((p) => [p.point.lng, p.point.lat] as [number, number]);

    let minLng = Infinity;
    let minLat = Infinity;
    let maxLng = -Infinity;
    let maxLat = -Infinity;
    for (const [lng, lat] of fitSource) {
      if (lng < minLng) minLng = lng;
      if (lat < minLat) minLat = lat;
      if (lng > maxLng) maxLng = lng;
      if (lat > maxLat) maxLat = lat;
    }
    if (!Number.isFinite(minLng)) return;

    const bounds = new mapgl.LngLatBoundsClass({
      southWest: [minLng, minLat],
      northEast: [maxLng, maxLat],
    });
    map.fitBounds(bounds, {
      padding: { top: 56, bottom: 56, left: 56, right: 56 },
      maxZoom: 12,
    });
  }, [points, route, mapReady]);

  // 6. Информационная карточка появляется рядом с выбранной точкой и следует за ней
  // при перемещении и масштабировании карты, не выходя за границы контейнера.
  useLayoutEffect(() => {
    const map = mapRef.current;
    const wrap = containerRef.current;
    if (!selected || !mapReady || !map || !wrap) {
      setPopupPos(null);
      return;
    }

    let frame = 0;

    const updatePosition = () => {
      const card = infoCardRef.current;
      const width = wrap.clientWidth;
      const height = wrap.clientHeight;
      if (!card || !width || !height) return;

      const cardWidth = card.offsetWidth || Math.min(340, width - 20);
      const cardHeight = card.offsetHeight || 150;
      const margin = 10;
      const gap = 18;

      if (!selected.point) {
        setPopupPos({
          left: cardWidth / 2 + margin + 4,
          top: cardHeight + margin + 4,
          placement: "top",
          arrowX: null,
        });
        return;
      }

      // Якорь карточки — сам маркер на экране (с учётом разведения
      // перекрывающихся номеров), а не только географическая координата.
      let pointX: number;
      let pointY: number;
      const markerEl = markerElsRef.current[selected.seq];
      if (markerEl && markerEl.isConnected) {
        const markerRect = markerEl.getBoundingClientRect();
        const wrapRect = wrap.getBoundingClientRect();
        pointX = markerRect.left + markerRect.width / 2 - wrapRect.left;
        pointY = markerRect.top + markerRect.height / 2 - wrapRect.top;
      } else {
        let projected: number[];
        try {
          projected = map.project([selected.point.lng, selected.point.lat]);
        } catch {
          return;
        }
        pointX = projected[0];
        pointY = projected[1];
      }

      const minLeft = cardWidth / 2 + margin;
      const maxLeft = Math.max(minLeft, width - cardWidth / 2 - margin);
      const left = Math.min(Math.max(pointX, minLeft), maxLeft);

      let placement: "top" | "bottom" = "top";
      let top = pointY - gap;
      if (top - cardHeight < margin) {
        placement = "bottom";
        top = pointY + gap;
      }
      if (placement === "bottom") {
        top = Math.min(Math.max(top, margin), Math.max(margin, height - cardHeight - margin));
      } else {
        top = Math.min(Math.max(top, cardHeight + margin), Math.max(cardHeight + margin, height - margin));
      }

      const cardLeft = left - cardWidth / 2;
      const arrowX = Math.min(Math.max(pointX - cardLeft, 20), cardWidth - 20);

      setPopupPos({
        left,
        top,
        placement,
        arrowX: placement === "top" || placement === "bottom" ? arrowX : null,
      });
    };

    const scheduleUpdate = () => {
      if (frame) window.cancelAnimationFrame(frame);
      frame = window.requestAnimationFrame(() => {
        frame = 0;
        updatePosition();
      });
    };

    updatePosition();
    scheduleUpdate();

    map.on("move", scheduleUpdate);
    map.on("moveend", scheduleUpdate);
    map.on("zoomend", scheduleUpdate);
    map.on("resize", scheduleUpdate);
    window.addEventListener("resize", scheduleUpdate);

    return () => {
      if (frame) window.cancelAnimationFrame(frame);
      map.off("move", scheduleUpdate);
      map.off("moveend", scheduleUpdate);
      map.off("zoomend", scheduleUpdate);
      map.off("resize", scheduleUpdate);
      window.removeEventListener("resize", scheduleUpdate);
    };
  }, [selected, mapReady]);

  const geocodedCount = points.filter((p) => p.point !== null).length;
  const gisCount = points.filter((p) => p.point?.source === "2gis").length;

  const subtitle = loading
    ? "Определяем координаты точек по адресам через 2ГИС..."
    : `Точек на маршруте: ${points.length} · на карте: ${geocodedCount}${
        gisCount > 0 ? ` · геокодировано через 2ГИС: ${gisCount}` : ""
      }`;

  const routeSummary = routing
    ? "Прокладываем маршрут по дорогам..."
    : route?.source === "osrm"
    ? `Маршрут проложен по дорогам: ${Math.round(route.distanceKm).toLocaleString(
        "ru-RU"
      )} км · ${formatRouteDuration(route.durationMin)}`
    : route?.source === "direct"
    ? "Не удалось получить дорожный маршрут — показана прямая линия между точками"
    : "";

  return (
    <div>
      <div className="map-toolbar">
        <div>
          <strong>Маршрут на карте 2ГИС</strong>
          <div className="map-subtitle">{subtitle}</div>
          {routeSummary && (
            <div
              className={`map-routing-status ${
                route?.source === "direct" ? "is-fallback" : ""
              }`}
            >
              {routeSummary}
            </div>
          )}
        </div>
      </div>

      {loading ? (
        <div className="map-loading">Геокодируем адреса точек маршрута...</div>
      ) : (
        <div className="map-canvas-shell">
          <div ref={containerRef} className="map-wrap" />

          {!mapReady && !mapError && (
            <div className="map-overlay-state">Загружаем карту 2ГИС...</div>
          )}
          {mapError && <div className="map-overlay-state">{mapError}</div>}

          {selected && (
            <div
              ref={infoCardRef}
              className={`map-info-card ${
                popupPos
                  ? `map-info-card--${popupPos.placement} ${
                      popupPos.arrowX === null ? "map-info-card--no-arrow" : ""
                    }`
                  : "map-info-card--hidden"
              }`}
              style={
                popupPos
                  ? ({
                      left: `${popupPos.left}px`,
                      top: `${popupPos.top}px`,
                      "--arrow-x": `${popupPos.arrowX ?? 50}px`,
                    } as React.CSSProperties)
                  : { left: 0, top: 0, visibility: "hidden" }
              }
              role="status"
            >
              <button
                type="button"
                className="map-info-close"
                onClick={() => setSelected(null)}
                aria-label="Закрыть информацию о точке"
              >
                ×
              </button>
              <div className="map-popup-seq">
                Точка {selected.seq} · День {selected.dayNumber} ·{" "}
                {kindLabel(selected.kind)}
              </div>
              <div className="map-info-title">
                {selected.title}
              </div>
              <div className="map-info-meta">
                {selected.startTime} · {selected.duration} мин ·{" "}
                {selected.cost > 0
                  ? `${selected.cost.toLocaleString("ru-RU")} ₽`
                  : "бесплатно"}
              </div>
              <div className="map-popup-addr">
                📍 {selected.address}
              </div>
            </div>
          )}
        </div>
      )}

      {!loading && (
        <div className="map-points-list">
          {points.map((p) => (
            <button
              key={`${p.dayNumber}-${p.seq}`}
              type="button"
              className={`map-point-row map-point-row-btn ${
                selected?.seq === p.seq ? "is-selected" : ""
              }`}
              onClick={() => setSelected(p)}
            >
              <span className={`map-point-num map-point-num-${p.kind}`}>{p.seq}</span>
              <div className="map-point-info">
                <div className="map-point-title">
                  <span className="map-point-kind">
                    {kindIcon(p.kind)} {kindLabel(p.kind)}
                  </span>
                  {p.title}
                </div>
                <div className="map-point-meta">
                  День {p.dayNumber} · {p.startTime} · {p.duration} мин ·{" "}
                  {p.cost > 0 ? `${p.cost.toLocaleString("ru-RU")} ₽` : "бесплатно"}
                </div>
                <div className="map-point-addr">{p.address}</div>
                {p.point ? (
                  <div className="map-point-coords">
                    {p.point.lat.toFixed(5)}, {p.point.lng.toFixed(5)}
                    {" · "}
                    {p.point.source === "2gis"
                      ? "2ГИС"
                      : "запасные координаты (адрес не найден геокодером)"}
                  </div>
                ) : (
                  <div className="map-point-coords">Не удалось определить координаты</div>
                )}
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
