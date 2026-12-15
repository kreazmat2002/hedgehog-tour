import React, { useState } from "react";
import { apiRequest } from "../../../shared/api/httpClient";

export interface StopItem {
  stop_id: string;
  location_id: string | null;
  order_index: number;
  start_time: string;
  end_time?: string;
  visit_duration_minutes: number;
  visit_cost: number;
  city_name: string;
  title: string;
  address_text: string;
  description?: string;
  category_label?: string;
  notes?: string;
  stop_kind?: string;
  photo_url?: string | null;
  is_replaced: boolean;
  latitude?: number | null;
  longitude?: number | null;
}

export interface DayPlan {
  day_number: number;
  day_date: string;
  day_title: string;
  stops: StopItem[];
}

interface AlternativeLoc {
  location_id: string;
  city_name: string;
  title: string;
  address_text: string;
  visit_duration_minutes: number;
  visit_cost: number;
}

interface DayEditorPanelProps {
  day: DayPlan;
  onApplyToTrip: (updatedStops: StopItem[]) => void;
  onCancel: () => void;
}

export const DayEditorPanel: React.FC<DayEditorPanelProps> = ({
  day,
  onApplyToTrip,
  onCancel,
}) => {
  const [stops, setStops] = useState<StopItem[]>(day.stops);
  const [editingIndex, setEditingIndex] = useState<number | null>(null);
  const [alternatives, setAlternatives] = useState<AlternativeLoc[]>([]);
  const [chosenAltId, setChosenAltId] = useState<string>("");
  const [previewSummary, setPreviewSummary] = useState<{
    cost: number;
    minutes: number;
  } | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(false);

  const openReplaceForStop = async (idx: number, stop: StopItem) => {
    setEditingIndex(idx);
    setChosenAltId("");
    setPreviewSummary(null);
    if (!stop.location_id) {
      setAlternatives([]);
      return;
    }
    const card = await apiRequest<{ alternatives: AlternativeLoc[] }>(
      `/api/trips/locations/${stop.location_id}`
    );
    setAlternatives(card.alternatives || []);
    if (card.alternatives?.[0]) {
      setChosenAltId(card.alternatives[0].location_id);
    }
  };

  const handlePreviewChanges = async () => {
    if (editingIndex === null || !chosenAltId) return;
    setLoadingPreview(true);
    try {
      const res = await apiRequest<{
        preview_stops: StopItem[];
        day_total_cost: number;
        day_total_minutes: number;
      }>("/api/trips/day/preview-changes", {
        method: "POST",
        body: JSON.stringify({
          day_stops: stops,
          stop_index: editingIndex,
          replacement_location_id: chosenAltId,
        }),
      });
      setStops(res.preview_stops);
      setPreviewSummary({
        cost: res.day_total_cost,
        minutes: res.day_total_minutes,
      });
    } finally {
      setLoadingPreview(false);
    }
  };

  return (
    <div className="panel" style={{ borderColor: "var(--brand-green)" }}>
      <div className="header-bar" style={{ marginBottom: 12 }}>
        <h3 style={{ margin: 0 }}>
          Редактирование · День {day.day_number} ({day.day_date})
        </h3>
        <button type="button" className="btn-light" onClick={onCancel}>
          Отменить
        </button>
      </div>

      {previewSummary && (
        <div className="preview-box">
          <strong>Предпросмотр изменений дня:</strong> время посещений —{" "}
          {previewSummary.minutes} мин, стоимость дня —{" "}
          {previewSummary.cost.toLocaleString("ru-RU")} ₽. Нажмите «Сохранить изменения дня», чтобы
          зафиксировать их в маршруте.
        </div>
      )}

      <div style={{ display: "grid", gap: 8, marginBottom: 14 }}>
        {stops.map((st, idx) => (
          <div
            key={st.stop_id}
            className={`item-card ${st.is_replaced ? "stop-replaced" : ""}`}
          >
            <div>
              <div>
                <strong>{st.start_time}</strong> · {st.title}
                {st.city_name ? ` (${st.city_name})` : ""}
              </div>
              <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 2 }}>
                {st.address_text} · Время: {st.visit_duration_minutes} мин · Стоимость:{" "}
                {st.visit_cost.toLocaleString("ru-RU")} ₽
              </div>
            </div>

            {st.location_id && (
              <button
                type="button"
                className="btn-light"
                onClick={() => openReplaceForStop(idx, st)}
              >
                Заменить →
              </button>
            )}
          </div>
        ))}
      </div>

      {editingIndex !== null && (
        <div className="panel" style={{ background: "#f9fbfa" }}>
          <div style={{ fontWeight: 600, marginBottom: 8 }}>
            Выберите вариант локации для замены:
          </div>

          {alternatives.length === 0 ? (
            <div style={{ color: "var(--text-muted)" }}>
              Нет других локаций в каталоге для замены этой точки.
            </div>
          ) : (
            <>
              <div style={{ display: "grid", gap: 8, marginBottom: 10 }}>
                {alternatives.map((alt) => (
                  <label
                    key={alt.location_id}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: 10,
                      borderRadius: 10,
                      border: "1px solid var(--border)",
                      background: "#fff",
                      cursor: "pointer",
                    }}
                  >
                    <span>
                      <input
                        type="radio"
                        name="alt-loc"
                        checked={chosenAltId === alt.location_id}
                        onChange={() => setChosenAltId(alt.location_id)}
                        style={{ marginRight: 8 }}
                      />
                      <strong>{alt.title}</strong> ({alt.city_name})
                    </span>
                    <span style={{ fontSize: 13 }}>
                      {alt.visit_duration_minutes} мин · {alt.visit_cost.toLocaleString("ru-RU")} ₽
                    </span>
                  </label>
                ))}
              </div>

              <button
                type="button"
                className="btn-green"
                disabled={!chosenAltId || loadingPreview}
                onClick={handlePreviewChanges}
              >
                {loadingPreview ? "Пересчёт..." : "Посмотреть изменения"}
              </button>
            </>
          )}
        </div>
      )}

      <div className="header-bar">
        <button type="button" className="btn-light" onClick={onCancel}>
          Не сохранять
        </button>
        <button
          type="button"
          className="btn-green"
          onClick={() => onApplyToTrip(stops)}
        >
          ✓ Сохранить изменения дня
        </button>
      </div>
    </div>
  );
};