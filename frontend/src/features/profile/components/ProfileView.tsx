import React, { useEffect, useState } from "react";
import { apiRequest } from "../../../shared/api/httpClient";
import { UserProfile } from "../../auth/types/auth.types";

interface SavedTripSummary {
  id: string;
  title: string;
  region_name: string;
  departure_city: string;
  start_date: string;
  end_date: string;
  days_count: number;
  budget: number;
  total_cost: number;
  transport_type: string;
}

interface ProfileResponse {
  user: UserProfile;
  trips_count: number;
  saved_trips: SavedTripSummary[];
}

interface ProfileViewProps {
  user: UserProfile;
  onLogout: () => void;
  onOpenTrip: (tripId: string) => void;
  onBackToPlanner: () => void;
}

export const ProfileView: React.FC<ProfileViewProps> = ({
  user,
  onLogout,
  onOpenTrip,
  onBackToPlanner,
}) => {
  const [trips, setTrips] = useState<SavedTripSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<ProfileResponse>("/api/profile")
      .then((res) => setTrips(res.saved_trips))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="panel header-bar">
        <div>
          <h2 style={{ margin: "0 0 4px" }}>{user.full_name}</h2>
          <div style={{ color: "var(--text-muted)", fontSize: 14 }}>
            {user.email} · Город отправления: {user.default_departure_city}
          </div>
          <div style={{ marginTop: 6, fontWeight: 600 }}>
            Сохранённых маршрутов: {trips.length}
          </div>
        </div>
        <div className="chip-row">
          <button type="button" className="btn-light" onClick={onBackToPlanner}>
            К планировщику
          </button>
          <button type="button" className="btn-light" onClick={onLogout}>
            Выйти
          </button>
        </div>
      </div>

      <div className="panel">
        <h3 style={{ marginTop: 0 }}>Сохранённые маршруты</h3>
        {loading ? (
          <div>Загрузка...</div>
        ) : trips.length === 0 ? (
          <div style={{ color: "var(--text-muted)" }}>Пока нет сохранённых маршрутов.</div>
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {trips.map((t) => (
              <div
                key={t.id}
                className="item-card"
                style={{ background: "var(--brand-green)", color: "#fff" }}
              >
                <div>
                  <div style={{ fontWeight: 700, fontSize: 16 }}>{t.title}</div>
                  <div style={{ fontSize: 13 }}>
                    {t.departure_city} → {t.region_name} · {t.start_date} — {t.end_date} ({t.days_count} дн.)
                  </div>
                  <div style={{ fontSize: 13, marginTop: 4 }}>
                    Итого: {t.total_cost.toLocaleString("ru-RU")} ₽ · Бюджет: {t.budget.toLocaleString("ru-RU")} ₽
                  </div>
                </div>
                <button type="button" className="btn-light" onClick={() => onOpenTrip(t.id)}>
                  Открыть
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};