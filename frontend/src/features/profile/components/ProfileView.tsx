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

function formatDate(iso: string): string {
  const d = new Date(`${iso}T00:00:00`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("ru-RU", { day: "numeric", month: "long" });
}

export const ProfileView: React.FC<ProfileViewProps> = ({
  user,
  onLogout,
  onOpenTrip,
  onBackToPlanner,
}) => {
  const [trips, setTrips] = useState<SavedTripSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<ProfileResponse>("/api/profile")
      .then((res) => setTrips(res.saved_trips))
      .catch((err) => setError(err instanceof Error ? err.message : "Не удалось загрузить профиль"))
      .finally(() => setLoading(false));
  }, []);

  const handleDeleteTrip = async (trip: SavedTripSummary) => {
    if (
      !window.confirm(
        `Удалить маршрут «${trip.title}»? Это действие нельзя отменить.`
      )
    ) {
      return;
    }
    setActionError(null);
    setDeletingId(trip.id);
    try {
      await apiRequest(`/api/trips/${trip.id}`, { method: "DELETE" });
      setTrips((prev) => prev.filter((item) => item.id !== trip.id));
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Не удалось удалить маршрут");
    } finally {
      setDeletingId(null);
    }
  };

  const initials =
    user.full_name
      .split(" ")
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("") || "Ё";

  return (
    <div>
      <div className="panel profile-card">
        <div className="profile-top">
          <div className="profile-avatar">{initials}</div>
          <div className="profile-info">
            <h2 className="profile-name">{user.full_name}</h2>
            <div className="profile-sub">
              {user.email} · Город отправления: {user.default_departure_city}
            </div>
            <div className="profile-count">Сохранённых поездок: {trips.length}</div>
          </div>
          <button
            type="button"
            className="icon-back logout-icon-btn"
            onClick={onLogout}
            title="Выйти"
            aria-label="Выйти из аккаунта"
          >
            <img src="/icons/logout.png" alt="" className="logout-icon" draggable={false} />
          </button>
        </div>
        <div className="chip-row profile-actions">
          <button type="button" className="btn-light" onClick={onBackToPlanner}>
            К планировщику
          </button>
          <button type="button" className="btn-light btn-logout" onClick={onLogout}>
            <img src="/icons/logout.png" alt="" className="logout-icon" draggable={false} />
            Выйти
          </button>
        </div>
      </div>

      <div className="panel">
        <h2 className="section-title">Ваши путешествия</h2>
        <div className="section-subtitle">Все сгенерированные вами поездки</div>
        {actionError && <div className="error-box">{actionError}</div>}
        {loading ? (
          <div className="empty-state">Загрузка...</div>
        ) : error ? (
          <div className="error-box">{error}</div>
        ) : trips.length === 0 ? (
          <div className="empty-state">Пока нет сохранённых маршрутов.</div>
        ) : (
          <div className="trips-grid">
            {trips.map((t) => (
              <div key={t.id} className="trip-card">
                <div className="trip-card-title">{t.title}</div>
                <div className="trip-card-route">
                  {t.departure_city} → {t.region_name}
                </div>
                <div className="trip-card-meta">
                  <div>
                    <div className="trip-card-label">Бюджет</div>
                    <div>{t.budget.toLocaleString("ru-RU")} ₽</div>
                  </div>
                  <div>
                    <div className="trip-card-label">Даты</div>
                    <div>
                      {formatDate(t.start_date)} — {formatDate(t.end_date)}
                    </div>
                  </div>
                </div>
                <div className="trip-card-bottom">
                  <span>
                    Итого: {t.total_cost.toLocaleString("ru-RU")} ₽ · {t.days_count} дн.
                  </span>
                  <div className="trip-card-actions">
                    <button
                      type="button"
                      className="btn-white-sm"
                      onClick={() => onOpenTrip(t.id)}
                    >
                      Открыть
                    </button>
                    <button
                      type="button"
                      className="btn-white-sm btn-delete-sm"
                      onClick={() => handleDeleteTrip(t)}
                      disabled={deletingId === t.id}
                    >
                      {deletingId === t.id ? "Удаляем..." : "Удалить"}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
