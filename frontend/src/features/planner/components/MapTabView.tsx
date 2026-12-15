import React, { useEffect, useState } from "react";
import { geocodeBy2Gis, GeoPoint } from "../../../shared/geocoding/twoGisGeocoder";
import { DayPlan } from "./DayEditorPanel";

interface MapTabViewProps {
  day: DayPlan;
}

interface MappedStop {
  title: string;
  address_text: string;
  point: GeoPoint | null;
}

export const MapTabView: React.FC<MapTabViewProps> = ({ day }) => {
  const [items, setItems] = useState<MappedStop[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    Promise.all(
      day.stops.map(async (s) => {
        const point = await geocodeBy2Gis(s.address_text);
        return { title: s.title, address_text: s.address_text, point };
      })
    ).then((res) => {
      if (active) {
        setItems(res);
        setLoading(false);
      }
    });
    return () => {
      active = false;
    };
  }, [day]);

  return (
    <div className="panel" style={{ background: "#eef5f0" }}>
      <div style={{ fontWeight: 700, marginBottom: 8 }}>
        Карта дня {day.day_number} (геокодирование адресов через 2ГИС, координаты в БД не хранятся)
      </div>

      {loading ? (
        <div>Геокодируем адреса точек через 2ГИС...</div>
      ) : (
        <div style={{ display: "grid", gap: 8 }}>
          {items.map((it, idx) => (
            <div
              key={idx}
              style={{
                background: "#fff",
                border: "1px solid var(--border)",
                borderRadius: 10,
                padding: 10,
              }}
            >
              <div>
                <strong>
                  {idx + 1}. {it.title}
                </strong>
              </div>
              <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                Адрес: {it.address_text}
              </div>
              <div style={{ fontSize: 12, marginTop: 4, color: "var(--brand-green-dark)" }}>
                {it.point
                  ? `Координаты: ${it.point.lat.toFixed(5)}, ${it.point.lng.toFixed(5)} (${it.point.source})`
                  : "Координаты не получены"}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};