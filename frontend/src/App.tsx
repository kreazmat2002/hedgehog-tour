import React, { useEffect, useState } from "react";
import "./styles/ezhtur.css";
import { apiRequest, getAuthToken, setAuthToken } from "./shared/api/httpClient";
import { TopBar } from "./shared/ui/TopBar";
import { AuthModal } from "./features/auth/components/AuthModal";
import { UserProfile } from "./features/auth/types/auth.types";
import { ProfileView } from "./features/profile/components/ProfileView";
import { NotificationsEmptyView } from "./features/profile/components/NotificationsEmptyView";
import { InterestBubbles } from "./features/planner/components/InterestBubbles";
import { DayEditorPanel, DayPlan, StopItem } from "./features/planner/components/DayEditorPanel";
import { MapTabView } from "./features/planner/components/MapTabView";

interface RegionItem {
  id: string;
  slug: string;
  name: string;
  summary: string;
  min_budget: number;
}

interface CityVariantItem {
  id: string;
  region_id: string;
  title: string;
  cities_sequence: string[];
  description: string;
  days_count: number;
  estimated_cost: number;
}

interface TripDetail {
  trip_id: string | null;
  title: string;
  region_name: string;
  departure_city: string;
  start_date: string;
  end_date: string;
  days_count: number;
  budget: number;
  total_cost: number;
  transport_type: string;
  preferences: Record<string, string[]>;
  free_text_wishes: string;
  is_saved: boolean;
  days: DayPlan[];
}

type ViewState =
  | "params"
  | "regions"
  | "cities"
  | "route"
  | "auth"
  | "profile"
  | "notifications";

export const App: React.FC = () => {
  const [view, setView] = useState<ViewState>("params");
  const [user, setUser] = useState<UserProfile | null>(null);

  // Форма параметров
  const [departureCity, setDepartureCity] = useState("Славгород");
  const [startDate, setStartDate] = useState("2026-05-29");
  const [endDate, setEndDate] = useState("2026-05-31");
  const [budget, setBudget] = useState(120000);
  const [transportType, setTransportType] = useState("Автомобиль");
  const [preferences, setPreferences] = useState<Record<string, string[]>>({
    "Горы": ["Виды и смотровые"],
  });
  const [freeTextWishes, setFreeTextWishes] = useState("");

  // Шаги выбора после параметров
  const [regions, setRegions] = useState<RegionItem[]>([]);
  const [selectedRegion, setSelectedRegion] = useState<RegionItem | null>(null);
  const [cityVariants, setCityVariants] = useState<CityVariantItem[]>([]);
  const [trip, setTrip] = useState<TripDetail | null>(null);

  // Просмотр и редактирование маршрута
  const [tab, setTab] = useState<"list" | "map">("list");
  const [selectedDayNum, setSelectedDayNum] = useState<number>(1);
  const [editingDayNum, setEditingDayNum] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (getAuthToken()) {
      apiRequest<{ user: UserProfile }>("/api/profile")
        .then((res) => setUser(res.user))
        .catch(() => setAuthToken(null));
    }
  }, []);

  const handleFindRegions = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    const list = await apiRequest<RegionItem[]>("/api/trips/regions", {
      method: "POST",
      body: JSON.stringify({
        departure_city: departureCity,
        start_date: startDate,
        end_date: endDate,
        budget,
        transport_type: transportType,
        preferences,
        free_text_wishes: freeTextWishes,
      }),
    });
    setRegions(list);
    setView("regions");
  };

  const handleChooseRegion = async (reg: RegionItem) => {
    setMessage(null);
    setSelectedRegion(reg);
    const variants = await apiRequest<CityVariantItem[]>(`/api/trips/regions/${reg.id}/city-variants`);
    setCityVariants(variants);
    setView("cities");
  };

  const handleChooseCityVariant = async (variant: CityVariantItem) => {
    if (!selectedRegion) return;
    setMessage(null);
    const built = await apiRequest<TripDetail>("/api/trips/build", {
      method: "POST",
      body: JSON.stringify({
        region_id: selectedRegion.id,
        variant_id: variant.id,
        params: {
          departure_city: departureCity,
          start_date: startDate,
          end_date: endDate,
          budget,
          transport_type: transportType,
          preferences,
          free_text_wishes: freeTextWishes,
        },
      }),
    });
    setTrip(built);
    setSelectedDayNum(1);
    setEditingDayNum(null);
    setView("route");
  };

  const handleSaveTripToProfile = async () => {
    if (!trip) return;
    if (!user) {
      setView("auth");
      return;
    }
    const saved = await apiRequest<{ trip_id: string; total_cost: number }>("/api/trips/save", {
      method: "POST",
      body: JSON.stringify(trip),
    });
    setTrip({ ...trip, trip_id: saved.trip_id, total_cost: saved.total_cost, is_saved: true });
    setMessage("Маршрут сохранён в вашем профиле.");
  };

  const handleDayChangesSaved = async (updatedStops: StopItem[]) => {
    if (!trip || editingDayNum === null) return;
    const nextDays = trip.days.map((d) =>
      d.day_number === editingDayNum ? { ...d, stops: updatedStops } : d
    );
    const nextCost = nextDays.reduce(
      (acc, d) => acc + d.stops.reduce((sAcc, s) => sAcc + Number(s.visit_cost || 0), 0),
      0
    );
    const updatedTrip: TripDetail = { ...trip, days: nextDays, total_cost: nextCost };
    setTrip(updatedTrip);
    setEditingDayNum(null);

    if (trip.trip_id && user) {
      await apiRequest(`/api/trips/${trip.trip_id}`, {
        method: "PUT",
        body: JSON.stringify(updatedTrip),
      });
      setMessage("Изменения дня сохранены в БД.");
    } else {
      setMessage("Изменения дня применены. Сохраните маршрут в профиль, чтобы записать в БД.");
    }
  };

  const handleOpenSavedTrip = async (tripId: string) => {
    const loaded = await apiRequest<TripDetail>(`/api/trips/${tripId}`);
    setTrip(loaded);
    setSelectedDayNum(1);
    setEditingDayNum(null);
    setView("route");
  };

  const activeDay = trip?.days.find((d) => d.day_number === selectedDayNum) || trip?.days[0] || null;
  const editingDay = trip?.days.find((d) => d.day_number === editingDayNum) || null;

  return (
    <div className="page-shell">
      <TopBar
        userFullName={user ? user.full_name : null}
        onHome={() => setView("params")}
        onAuthOrProfile={() => setView(user ? "profile" : "auth")}
        onNotifications={() => setView("notifications")}
      />

      {message && <div className="preview-box">{message}</div>}

      {view === "params" && (
        <form onSubmit={handleFindRegions} className="panel">
          <h2 style={{ marginTop: 0 }}>Параметры поездки</h2>

          <div style={{ marginBottom: 12 }}>
            <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
              Город отправления
            </label>
            <input
              className="field-input"
              value={departureCity}
              onChange={(e) => setDepartureCity(e.target.value)}
              required
            />
          </div>

          <div className="grid-2" style={{ marginBottom: 12 }}>
            <div>
              <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>Дата начала</label>
              <input
                type="date"
                className="field-input"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                required
              />
            </div>
            <div>
              <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
                Дата окончания
              </label>
              <input
                type="date"
                className="field-input"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                required
              />
            </div>
          </div>

          <div style={{ marginBottom: 14 }}>
            <div className="header-bar" style={{ marginBottom: 6 }}>
              <label style={{ fontWeight: 600 }}>Бюджет (₽)</label>
              <strong>{budget.toLocaleString("ru-RU")} ₽</strong>
            </div>
            <input
              type="range"
              min={15000}
              max={300000}
              step={5000}
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value))}
              style={{ width: "100%", accentColor: "var(--brand-green)" }}
            />
            <input
              type="number"
              className="field-input"
              style={{ marginTop: 6 }}
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value) || 0)}
            />
          </div>

          <div style={{ marginBottom: 14 }}>
            <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
              Транспорт
            </label>
            <div className="chip-row">
              {["Автомобиль", "Самолёт", "Поезд", "Автобус", "Не важно"].map((tr) => (
                <button
                  key={tr}
                  type="button"
                  className={`bubble-btn ${transportType === tr ? "active" : ""}`}
                  onClick={() => setTransportType(tr)}
                >
                  {tr}
                </button>
              ))}
            </div>
          </div>

          <div style={{ marginBottom: 14 }}>
            <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
              Предпочтения
            </label>
            <InterestBubbles value={preferences} onChange={setPreferences} />
          </div>

          <div style={{ marginBottom: 16 }}>
            <label style={{ display: "block", fontWeight: 600, marginBottom: 6 }}>
              Дополнительные пожелания
            </label>
            <textarea
              className="field-input"
              rows={3}
              value={freeTextWishes}
              onChange={(e) => setFreeTextWishes(e.target.value)}
              placeholder="Напишите пожелания к поездке..."
            />
          </div>

          <button type="submit" className="btn-green" style={{ width: "100%" }}>
            Подобрать регионы
          </button>
        </form>
      )}

      {view === "regions" && (
        <div className="panel">
          <div className="header-bar" style={{ marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Регионы из БД</h2>
            <button type="button" className="btn-light" onClick={() => setView("params")}>
              Назад к параметрам
            </button>
          </div>

          <div style={{ display: "grid", gap: 10 }}>
            {regions.map((reg) => (
              <div key={reg.id} className="item-card">
                <div>
                  <strong>{reg.name}</strong>
                  <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 4 }}>
                    {reg.summary}
                  </div>
                  <div style={{ fontSize: 12, marginTop: 4, color: "var(--brand-green-dark)" }}>
                    Ориентировочный бюджет от {reg.min_budget.toLocaleString("ru-RU")} ₽
                  </div>
                </div>
                <button type="button" className="btn-green" onClick={() => handleChooseRegion(reg)}>
                  Выбрать регион
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {view === "cities" && selectedRegion && (
        <div className="panel">
          <div className="header-bar" style={{ marginBottom: 12 }}>
            <h2 style={{ margin: 0 }}>Варианты по городам · {selectedRegion.name}</h2>
            <button type="button" className="btn-light" onClick={() => setView("regions")}>
              К регионам
            </button>
          </div>

          <div style={{ display: "grid", gap: 10 }}>
            {cityVariants.map((v) => (
              <div key={v.id} className="item-card">
                <div>
                  <strong>{v.title}</strong>
                  <div style={{ fontSize: 14, fontWeight: 600, marginTop: 4 }}>
                    Города: {v.cities_sequence.join(" → ")}
                  </div>
                  <div style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 2 }}>
                    {v.description} · {v.days_count} дн. · ~{v.estimated_cost.toLocaleString("ru-RU")} ₽
                  </div>
                </div>
                <button
                  type="button"
                  className="btn-green"
                  onClick={() => handleChooseCityVariant(v)}
                >
                  Открыть маршрут
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {view === "route" && trip && (
        <>
          {editingDay ? (
            <DayEditorPanel
              day={editingDay}
              onApplyToTrip={handleDayChangesSaved}
              onCancel={() => setEditingDayNum(null)}
            />
          ) : (
            <div className="panel">
              <div className="header-bar" style={{ marginBottom: 12 }}>
                <button type="button" className="btn-light" onClick={() => setView("cities")}>
                  ← К вариантам городов
                </button>
                <button type="button" className="btn-green" onClick={handleSaveTripToProfile}>
                  ✓ Сохранить маршрут
                </button>
              </div>

              <div
                style={{
                  background: "#16243e",
                  color: "#fff",
                  borderRadius: 14,
                  padding: 14,
                  marginBottom: 12,
                }}
              >
                <h2 style={{ margin: "0 0 6px" }}>{trip.title}</h2>
                <div style={{ fontSize: 13 }}>
                  {trip.departure_city} → {trip.region_name} · {trip.start_date} — {trip.end_date} ·
                  Итого: {trip.total_cost.toLocaleString("ru-RU")} ₽
                </div>
              </div>

              <div className="grid-2" style={{ marginBottom: 12 }}>
                <button
                  type="button"
                  className={tab === "list" ? "btn-green" : "btn-light"}
                  onClick={() => setTab("list")}
                >
                  Список
                </button>
                <button
                  type="button"
                  className={tab === "map" ? "btn-green" : "btn-light"}
                  onClick={() => setTab("map")}
                >
                  Карта
                </button>
              </div>

              <div className="chip-row" style={{ marginBottom: 12 }}>
                {trip.days.map((d) => (
                  <button
                    key={d.day_number}
                    type="button"
                    className={`bubble-btn ${d.day_number === activeDay?.day_number ? "active" : ""}`}
                    onClick={() => setSelectedDayNum(d.day_number)}
                  >
                    День {d.day_number}
                  </button>
                ))}
              </div>

              {activeDay && (
                <div>
                  <div className="header-bar" style={{ marginBottom: 10 }}>
                    <strong>
                      День {activeDay.day_number} · {activeDay.day_date} ({activeDay.day_title})
                    </strong>
                    <button
                      type="button"
                      className="btn-light"
                      onClick={() => {
                        if (!user) {
                          setView("auth");
                          return;
                        }
                        setEditingDayNum(activeDay.day_number);
                      }}
                    >
                      ✎ Редактировать день
                    </button>
                  </div>

                  {tab === "map" ? (
                    <MapTabView day={activeDay} />
                  ) : (
                    <div style={{ display: "grid", gap: 8 }}>
                      {activeDay.stops.map((s) => (
                        <div
                          key={s.stop_id}
                          className={`item-card ${s.is_replaced ? "stop-replaced" : ""}`}
                        >
                          <div>
                            <div>
                              <strong>{s.start_time}</strong> · {s.title}
                            </div>
                            <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                              {s.address_text} · Время: {s.visit_duration_minutes} мин · Стоимость:{" "}
                              {s.visit_cost.toLocaleString("ru-RU")} ₽
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </>
      )}

      {view === "auth" && (
        <AuthModal
          onSuccess={(logged) => {
            setUser(logged);
            setView(trip ? "route" : "profile");
          }}
          onCancel={() => setView(trip ? "route" : "params")}
        />
      )}

      {view === "profile" && user && (
        <ProfileView
          user={user}
          onLogout={() => {
            setAuthToken(null);
            setUser(null);
            setView("params");
          }}
          onOpenTrip={handleOpenSavedTrip}
          onBackToPlanner={() => setView("params")}
        />
      )}

      {view === "notifications" && (
        <NotificationsEmptyView onBack={() => setView(user ? "profile" : "params")} />
      )}
    </div>
  );
};