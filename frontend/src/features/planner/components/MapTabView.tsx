import React, { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { geocodeBy2Gis, GeoPoint } from "../../../shared/geocoding/twoGisGeocoder";
import { DayPlan, StopItem } from "./DayEditorPanel";

interface MapTabViewProps {
  days: DayPlan[];
  activeDayNumber?: number;
}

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

interface DisplayPoint extends RouteMapPoint {
  point: GeoPoint;
  lat: number;
  lng: number;
  offsetX: number;
  offsetY: number;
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

export const MapTabView: React.FC<MapTabViewProps> = ({ days }) => {
  const [points, setPoints] = useState<RouteMapPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layersRef = useRef<L.LayerGroup | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);

    // На карте показываем только значимые точки: выезд, локации, отели и возвращение.
    // Промежуточные «Переезды» не выводим — их заменяет линия маршрута между точками.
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

  // Создание карты Leaflet и отрисовка маршрута
  useEffect(() => {
    if (loading || !containerRef.current) return;

    if (!mapRef.current) {
      mapRef.current = L.map(containerRef.current, {
        zoomControl: true,
        scrollWheelZoom: true,
      }).setView([55, 60], 4);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: "&copy; OpenStreetMap",
        maxZoom: 18,
      }).addTo(mapRef.current);
      layersRef.current = L.layerGroup().addTo(mapRef.current);
    }

    const map = mapRef.current;
    const layers = layersRef.current;
    if (!layers) return;
    layers.clearLayers();

    const valid = points.filter(
      (p): p is RouteMapPoint & { point: GeoPoint } => p.point !== null
    );
    if (valid.length === 0) return;

    const display: DisplayPoint[] = valid.map((p) => ({
      ...p,
      lat: p.point.lat,
      lng: p.point.lng,
      offsetX: 0,
      offsetY: 0,
    }));

    // Если несколько точек совпадают по координатам (например, выезд и возвращение
    // в один и тот же город), разводим иконки в пикселях, чтобы были видны все номера.
    const groups = new Map<string, DisplayPoint[]>();
    for (const p of display) {
      const key = `${p.lat.toFixed(4)},${p.lng.toFixed(4)}`;
      const list = groups.get(key);
      if (list) list.push(p);
      else groups.set(key, [p]);
    }
    for (const group of groups.values()) {
      if (group.length < 2) continue;
      const radius = group.length === 2 ? 15 : 18;
      group.forEach((p, idx) => {
        const angle = (2 * Math.PI * idx) / group.length - Math.PI / 2;
        p.offsetX = Math.cos(angle) * radius;
        p.offsetY = Math.sin(angle) * radius;
      });
    }

    // Линия маршрута идёт по реальным координатам точек в порядке следования.
    const coordinates: L.LatLngExpression[] = valid.map((p) => [
      p.point.lat,
      p.point.lng,
    ]);

    if (coordinates.length > 1) {
      L.polyline(coordinates, {
        color: "#35b2a2",
        weight: 4,
        opacity: 0.9,
        lineJoin: "round",
      }).addTo(layers);
      L.polyline(coordinates, {
        color: "#ffffff",
        weight: 1.5,
        opacity: 0.7,
      }).addTo(layers);
    }

    const ICON_SIZE = 26;
    const MIN_DIST = 29;
    const createIcon = (p: DisplayPoint, offsetX: number, offsetY: number) =>
      L.divIcon({
        className: "route-marker-wrapper",
        html: `<div class="route-marker route-marker-${p.kind}" title="${kindLabel(
          p.kind
        )}">${p.seq}</div>`,
        iconSize: [ICON_SIZE, ICON_SIZE],
        // Смещение в пикселях: центр иконки = точка на карте + (offsetX, offsetY)
        iconAnchor: [ICON_SIZE / 2 - offsetX, ICON_SIZE / 2 - offsetY],
        popupAnchor: [offsetX, -ICON_SIZE / 2 - offsetY],
      });

    const entries = display.map((p) => {
      const marker = L.marker([p.lat, p.lng], {
        icon: createIcon(p, 0, 0),
      }).addTo(layers);
      marker.bindPopup(
        `<div class="map-popup">
          <div class="map-popup-seq">Точка ${p.seq} · День ${p.dayNumber} · ${kindLabel(
          p.kind
        )}</div>
          <b>${escapeHtml(p.title)}</b>
          <div>${escapeHtml(p.startTime)} · ${p.duration} мин · ${
          p.cost > 0 ? `${p.cost.toLocaleString("ru-RU")} ₽` : "бесплатно"
        }</div>
          <div class="map-popup-addr">${escapeHtml(p.address)}</div>
        </div>`
      );
      return { marker, p };
    });

    // Разводим перекрывающиеся маркеры в экранных пикселях (без изменения
    // координат маршрута), чтобы при любом масштабе были видны все номера точек.
    const layoutMarkers = () => {
      const bases = entries.map(({ marker }) =>
        map.latLngToContainerPoint(marker.getLatLng())
      );
      const offsets = entries.map(() => ({ x: 0, y: 0 }));

      for (let iter = 0; iter < 80; iter++) {
        let moved = false;
        for (let i = 0; i < entries.length; i++) {
          for (let j = i + 1; j < entries.length; j++) {
            let dx = bases[i].x + offsets[i].x - (bases[j].x + offsets[j].x);
            let dy = bases[i].y + offsets[i].y - (bases[j].y + offsets[j].y);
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

      entries.forEach(({ marker, p }, idx) => {
        marker.setIcon(createIcon(p, offsets[idx].x, offsets[idx].y));
      });
    };

    map.fitBounds(L.latLngBounds(coordinates), { padding: [60, 60], maxZoom: 12 });
    // Пересчёт размера контейнера после переключения вкладки
    window.setTimeout(() => {
      map.invalidateSize();
      layoutMarkers();
      map.on("zoomend", layoutMarkers);
      map.on("resize", layoutMarkers);
    }, 50);

    return () => {
      map.off("zoomend", layoutMarkers);
      map.off("resize", layoutMarkers);
    };
  }, [points, loading]);

  useEffect(() => {
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        layersRef.current = null;
      }
    };
  }, []);

  const geocodedCount = points.filter((p) => p.point !== null).length;
  const gisCount = points.filter((p) => p.point?.source === "2gis").length;

  return (
    <div>
      <div className="map-toolbar">
        <div>
          <strong>Маршрут на карте</strong>
          <div className="map-subtitle">
            {loading
              ? "Определяем координаты точек по адресам через 2ГИС..."
              : `Точек на маршруте: ${points.length} · на карте: ${geocodedCount}${
                  gisCount > 0 ? ` · геокодировано через 2ГИС: ${gisCount}` : ""
                }`}
          </div>
        </div>
      </div>

      {loading ? (
        <div className="map-loading">Геокодируем адреса точек маршрута...</div>
      ) : (
        <div ref={containerRef} className="map-wrap" />
      )}

      {!loading && (
        <div className="map-points-list">
          {points.map((p) => (
            <div key={`${p.dayNumber}-${p.seq}`} className="map-point-row">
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
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

function escapeHtml(value: string): string {
  return String(value || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
