import React, { useEffect, useRef, useState } from "react";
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
import { LocationDetailModal } from "./features/planner/components/LocationDetailModal";

interface RegionItem {
  id: string;
  slug: string;
  name: string;
  summary: string;
  tags?: string[];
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
  region_id?: string | null;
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
  cover_photo_url?: string | null;
  days: DayPlan[];
}

type ViewState =
  | "welcome"
  | "params"
  | "regions"
  | "cities"
  | "route"
  | "auth"
  | "profile"
  | "notifications";

type StopKind = "departure" | "return" | "transfer" | "hotel" | "location";

function parseRuDate(iso: string): Date | null {
  const d = new Date(`${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? null : d;
}

function formatDayLabel(iso: string): string {
  const d = parseRuDate(iso);
  if (!d) return iso;
  return d.toLocaleDateString("ru-RU", { day: "numeric", month: "long", weekday: "short" });
}

function formatRange(startIso: string, endIso: string): string {
  const start = parseRuDate(startIso);
  const end = parseRuDate(endIso);
  if (!start || !end) return `${startIso} — ${endIso}`;
  const sameYear = start.getFullYear() === end.getFullYear();
  const startText = start.toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "long",
    ...(sameYear ? {} : { year: "numeric" }),
  });
  const endText = end.toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
  return `${startText} — ${endText}`;
}

function formatDuration(minutes: number): string {
  const total = Math.max(0, Math.round(Number(minutes) || 0));
  const hours = Math.floor(total / 60);
  const mins = total % 60;
  if (hours && mins) return `${hours} ч ${mins} мин`;
  if (hours) return `${hours} ч`;
  return `${mins} мин`;
}

function detectTransport(title: string): string {
  const t = (title || "").toLowerCase();
  if (t.includes("самолёт") || t.includes("самолет")) return "Самолёт";
  if (t.includes("поезд")) return "Поезд";
  if (t.includes("автобус")) return "Автобус";
  if (t.includes("автомобил")) return "Автомобиль";
  return "";
}

function getStopKind(stop: StopItem): StopKind {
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

function stopIcon(stop: StopItem): string {
  const kind = getStopKind(stop);
  const t = (stop.title || "").toLowerCase();
  if (kind === "hotel") return "🏨";
  if (kind === "return") return "🏠";
  if (kind === "departure" || kind === "transfer") {
    if (t.includes("самолёт") || t.includes("самолет")) return "✈️";
    if (t.includes("поезд")) return "🚆";
    if (t.includes("автобус")) return "🚌";
    return "🚗";
  }
  if (t.includes("водопад") || t.includes("озер") || t.includes("река")) return "💧";
  if (t.includes("крепост") || t.includes("музе")) return "🏰";
  if (t.includes("парк") || t.includes("набереж") || t.includes("каньон")) return "🌲";
  if (t.includes("смотров") || t.includes("гора") || t.includes("палец")) return "⛰";
  return "📍";
}

function getStopTags(stop: StopItem): string[] {
  const kind = getStopKind(stop);
  const t = (stop.title || "").toLowerCase();
  const transport = detectTransport(stop.title);
  const tags: string[] = [];

  if (kind === "departure") {
    tags.push("Выезд");
    if (transport) tags.push(transport);
    return tags;
  }
  if (kind === "return") {
    tags.push("Возвращение");
    if (transport) tags.push(transport);
    return tags;
  }
  if (kind === "transfer") {
    tags.push("Переезд");
    if (transport) tags.push(transport);
    return tags;
  }
  if (kind === "hotel") {
    if (t.includes("отель") || t.includes("гостиниц")) tags.push("Отель");
    else tags.push("Размещение");
    tags.push("Ночлег");
    return tags;
  }

  if (stop.category_label) tags.push(stop.category_label);
  if (t.includes("смотров")) tags.push("Смотровая площадка");
  else if (t.includes("водопад")) tags.push("Водопад");
  else if (t.includes("озер")) tags.push("Озеро");
  else if (t.includes("крепост")) tags.push("Крепость");
  else if (t.includes("парк")) tags.push("Парк");
  else if (t.includes("набереж")) tags.push("Набережная");

  const joined = `${stop.category_label || ""} ${stop.title}`.toLowerCase();
  if (joined.includes("гор") || joined.includes("озёр") || joined.includes("озер") || joined.includes("водопад") || joined.includes("парк") || joined.includes("лес")) {
    if (!tags.includes("Природа")) tags.push("Природа");
  }
  if (joined.includes("истор") || joined.includes("крепост") || joined.includes("музе")) {
    if (!tags.includes("История")) tags.push("История");
  }
  return tags;
}

const StopVisual: React.FC<{ stop: StopItem }> = ({ stop }) => {
  const [failed, setFailed] = useState(false);
  const kind = getStopKind(stop);

  useEffect(() => {
    setFailed(false);
  }, [stop.photo_url]);

  if (stop.photo_url && !failed) {
    return (
      <img
        className="stop-thumb"
        src={stop.photo_url}
        alt=""
        loading="lazy"
        onError={() => setFailed(true)}
      />
    );
  }

  return (
    <div className={`stop-icon stop-icon-${kind}`} aria-hidden="true">
      {stopIcon(stop)}
    </div>
  );
};

export const App: React.FC = () => {
  const [view, setView] = useState<ViewState>("welcome");
  const [user, setUser] = useState<UserProfile | null>(null);

  // Форма параметров
  const [departureCity, setDepartureCity] = useState("Славгород");
  const [startDate, setStartDate] = useState("2026-05-29");
  const [endDate, setEndDate] = useState("2026-05-31");
  const [budget, setBudget] = useState(120000);
  const [transportType, setTransportType] = useState("Автомобиль");
  const [preferences, setPreferences] = useState<Record<string, string[]>>({
    Горы: ["Виды и смотровые"],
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
  const [locationId, setLocationId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<string | null>(null);

  // Действие, которое нужно продолжить после входа/регистрации
  const [pendingSave, setPendingSave] = useState(false);
  const [pendingEditDay, setPendingEditDay] = useState<number | null>(null);
  const saveInFlightRef = useRef(false);
  const routeStickyRef = useRef<HTMLDivElement | null>(null);
  const [showScrollTop, setShowScrollTop] = useState(false);

  useEffect(() => {
    if (getAuthToken()) {
      apiRequest<{ user: UserProfile }>("/api/profile")
        .then((res) => setUser(res.user))
        .catch(() => setAuthToken(null));
    }
  }, []);

  useEffect(() => {
    const onScroll = () => {
      const next = window.scrollY > 260;
      setShowScrollTop((prev) => (prev === next ? prev : next));
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const describeError = (err: unknown, fallback: string) =>
    err instanceof Error && err.message ? err.message : fallback;

  const goHome = () => {
    setView("welcome");
    setTrip(null);
    setSelectedRegion(null);
    setCityVariants([]);
    setEditingDayNum(null);
    setPendingSave(false);
    setPendingEditDay(null);
    setError(null);
    setMessage(null);
  };

  const handleFindRegions = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    setLoading("regions");
    try {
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
    } catch (err) {
      setError(describeError(err, "Не удалось подобрать регионы. Проверьте соединение с сервером."));
    } finally {
      setLoading(null);
    }
  };

  const handleChooseRegion = async (reg: RegionItem) => {
    setMessage(null);
    setError(null);
    setLoading("variants");
    try {
      setSelectedRegion(reg);
      const variants = await apiRequest<CityVariantItem[]>(
        `/api/trips/regions/${reg.id}/city-variants`
      );
      setCityVariants(variants);
      setView("cities");
    } catch (err) {
      setError(describeError(err, "Не удалось загрузить варианты маршрута по городам."));
    } finally {
      setLoading(null);
    }
  };

  const handleChooseCityVariant = async (variant: CityVariantItem) => {
    if (!selectedRegion) return;
    setMessage(null);
    setError(null);
    setLoading("build");
    try {
      const built = await apiRequest<TripDetail>("/api/trips/build", {
        method: "POST",
        body: JSON.stringify({
          region_id: selectedRegion.id,
          variant_id: variant.id || null,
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
      setSelectedDayNum(built.days[0]?.day_number ?? 1);
      setEditingDayNum(null);
      setTab("list");
      setView("route");
    } catch (err) {
      setError(describeError(err, "Не удалось открыть маршрут."));
    } finally {
      setLoading(null);
    }
  };

  const performSaveTrip = async (toSave: TripDetail) => {
    if (saveInFlightRef.current) return;
    saveInFlightRef.current = true;
    setError(null);
    setMessage(null);
    setLoading("save");
    try {
      const saved = await apiRequest<{ trip_id: string; total_cost: number }>("/api/trips/save", {
        method: "POST",
        body: JSON.stringify(toSave),
      });
      setTrip((prev) =>
        prev
          ? {
              ...prev,
              trip_id: saved.trip_id,
              total_cost: saved.total_cost,
              is_saved: true,
            }
          : prev
      );
      setMessage("Маршрут сохранён в вашем профиле.");
    } catch (err) {
      setError(describeError(err, "Не удалось сохранить маршрут."));
    } finally {
      saveInFlightRef.current = false;
      setLoading(null);
    }
  };

  const handleSaveTripToProfile = () => {
    if (!trip || loading === "save" || trip.is_saved) return;
    if (!user) {
      setError(null);
      setPendingSave(true);
      setView("auth");
      return;
    }
    void performSaveTrip(trip);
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
    setError(null);

    if (trip.trip_id && user) {
      setLoading("day-save");
      try {
        await apiRequest(`/api/trips/${trip.trip_id}`, {
          method: "PUT",
          body: JSON.stringify(updatedTrip),
        });
        setMessage("Изменения дня сохранены в БД.");
      } catch (err) {
        setError(describeError(err, "Не удалось сохранить изменения дня."));
      } finally {
        setLoading(null);
      }
    } else {
      setMessage(
        "Изменения дня применены. Сохраните маршрут в профиль, чтобы записать в БД."
      );
    }
  };

  const handleOpenSavedTrip = async (tripId: string) => {
    setError(null);
    setMessage(null);
    setLoading("open");
    try {
      const loaded = await apiRequest<TripDetail>(`/api/trips/${tripId}`);
      setTrip(loaded);
      setSelectedDayNum(loaded.days[0]?.day_number ?? 1);
      setEditingDayNum(null);
      setTab("list");
      setView("route");
    } catch (err) {
      setError(describeError(err, "Не удалось открыть сохранённый маршрут."));
    } finally {
      setLoading(null);
    }
  };

  const handleDeleteCurrentTrip = async () => {
    if (!trip) return;
    if (!trip.trip_id || !user) {
      setTrip(null);
      setView("welcome");
      return;
    }
    if (!window.confirm(`Удалить маршрут «${trip.title}»? Это действие нельзя отменить.`)) {
      return;
    }
    setError(null);
    setMessage(null);
    setLoading("delete");
    try {
      await apiRequest(`/api/trips/${trip.trip_id}`, { method: "DELETE" });
      setTrip(null);
      setEditingDayNum(null);
      setSelectedRegion(null);
      setCityVariants([]);
      setMessage("Маршрут удалён из профиля.");
      setView("profile");
    } catch (err) {
      setError(describeError(err, "Не удалось удалить маршрут."));
    } finally {
      setLoading(null);
    }
  };

  const handleRouteBack = () => {
    if (selectedRegion && cityVariants.length > 0) {
      setView("cities");
    } else if (user) {
      setView("profile");
    } else {
      setView("welcome");
    }
  };

  const handleDayPillClick = (dayNumber: number) => {
    setSelectedDayNum(dayNumber);
    window.setTimeout(() => {
      const el = document.getElementById(`day-card-${dayNumber}`);
      if (!el) return;
      const stickyHeight = routeStickyRef.current?.getBoundingClientRect().height ?? 0;
      const top = el.getBoundingClientRect().top + window.scrollY - stickyHeight - 14;
      window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
    }, 0);
  };

  const handleTabChange = (nextTab: "list" | "map") => {
    setTab(nextTab);
    window.setTimeout(() => {
      document.querySelector(".route-panel")?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 0);
  };

  const handleAuthSuccess = (logged: UserProfile) => {
    setUser(logged);
    setError(null);
    setMessage(null);
    if (logged.default_departure_city) {
      setDepartureCity(logged.default_departure_city);
    }
    if (trip) {
      setView("route");
      if (pendingSave) {
        setPendingSave(false);
        void performSaveTrip(trip);
      }
      if (pendingEditDay !== null) {
        setEditingDayNum(pendingEditDay);
        setPendingEditDay(null);
      }
    } else {
      setPendingSave(false);
      setPendingEditDay(null);
      setView("profile");
    }
  };

  const activeDay =
    trip?.days.find((d) => d.day_number === selectedDayNum) || trip?.days[0] || null;
  const editingDay = trip?.days.find((d) => d.day_number === editingDayNum) || null;

  const heroStyle = trip?.cover_photo_url
    ? ({
        "--hero-photo": `url("${encodeURI(trip.cover_photo_url).replace(/"/g, "%22")}")`,
      } as React.CSSProperties)
    : undefined;

  return (
    <div className={`page-shell ${view === "route" ? "page-shell--route" : ""}`}>
      <TopBar
        userFullName={user ? user.full_name : null}
        onHome={goHome}
        onAuthOrProfile={() => {
          setError(null);
          setMessage(null);
          setView(user ? "profile" : "auth");
        }}
        onNotifications={() => {
          setError(null);
          setMessage(null);
          setView("notifications");
        }}
      />

      {error && <div className="error-box">{error}</div>}
      {message && <div className="preview-box">{message}</div>}

      {view === "welcome" && (
        <section className="welcome-screen">
          <div className="welcome-card">
            <div className="welcome-copy">
              <img
                src="/logo-full.png"
                alt="Ёжтур — умный планировщик путешествий"
                className="welcome-logo"
                draggable={false}
              />
              <div className="welcome-eyebrow">Умный планировщик путешествий</div>
              <h1 className="welcome-title">
                Маршрут по России — <span>за несколько минут</span>
              </h1>
              <p className="welcome-text">
                Выберите бюджет, даты и интересы — «Ёжтур» подберёт регион, готовый маршрут по
                городам, рассчитает переезды, отели и покажет всё на карте.
              </p>
              <button
                type="button"
                className="btn-green btn-hero"
                onClick={() => {
                  setError(null);
                  setMessage(null);
                  setView("params");
                }}
              >
                Сформировать маршрут <span aria-hidden="true">→</span>
              </button>
              <div className="welcome-points">
                <span>✓ Готовые маршруты из базы</span>
                <span>✓ Выезд, переезды и отели</span>
                <span>✓ Карта и план по дням</span>
              </div>
            </div>

            <div className="welcome-preview" aria-hidden="true">
              <div className="preview-glow" />
              <div className="preview-badge">Горный Алтай · 3 дня</div>
              <div className="preview-route-line">
                <span className="preview-dot">1</span>
                <span className="preview-line" />
                <span className="preview-dot">2</span>
                <span className="preview-line" />
                <span className="preview-dot">3</span>
              </div>
              <div className="preview-cards">
                <div className="preview-stop">
                  <span>🏞</span>
                  <div>
                    <b>Камышлинский водопад</b>
                    <small>4 ч · 500 ₽</small>
                  </div>
                </div>
                <div className="preview-stop">
                  <span>🚗</span>
                  <div>
                    <b>Переезд Майма → Чемал</b>
                    <small>1 ч · 550 ₽</small>
                  </div>
                </div>
                <div className="preview-stop">
                  <span>🏨</span>
                  <div>
                    <b>Отель «Катунь»</b>
                    <small>ночь · 3 800 ₽</small>
                  </div>
                </div>
              </div>
            </div>
          </div>

        </section>
      )}

      {view === "params" && (
        <form onSubmit={handleFindRegions} className="panel params-panel">
          <div className="params-head">
            <button
              type="button"
              className="icon-back"
              onClick={() => {
                setError(null);
                setMessage(null);
                setView("welcome");
              }}
              aria-label="На главную"
            >
              ←
            </button>
            <div className="params-heading">
              <h2 className="form-title">Параметры поездки</h2>
              <div className="form-subtitle" style={{ marginBottom: 0 }}>
                Настройте путешествие под себя
              </div>
            </div>
            <span style={{ width: 40 }} />
          </div>

          <div className="params-grid">
            <div className="form-section">
              <div className="header-bar" style={{ marginBottom: 8 }}>
                <label className="form-label" style={{ marginBottom: 0 }}>
                  Бюджет
                </label>
                <span className="budget-value">{budget.toLocaleString("ru-RU")} ₽</span>
              </div>
              <input
                type="range"
                className="budget-slider"
                min={15000}
                max={300000}
                step={5000}
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
              />
              <input
                type="number"
                className="field-input"
                style={{ marginTop: 10 }}
                value={budget}
                min={0}
                onChange={(e) => setBudget(Number(e.target.value) || 0)}
                placeholder="Или введите сумму"
              />
            </div>

            <div className="form-section">
              <label className="form-label">Период поездки</label>
              <div className="grid-2">
                <div>
                  <div className="form-hint">с</div>
                  <input
                    type="date"
                    className="field-input"
                    value={startDate}
                    onChange={(e) => setStartDate(e.target.value)}
                    required
                  />
                </div>
                <div>
                  <div className="form-hint">по</div>
                  <input
                    type="date"
                    className="field-input"
                    value={endDate}
                    onChange={(e) => setEndDate(e.target.value)}
                    required
                  />
                </div>
              </div>
            </div>

            <div className="form-section">
              <label className="form-label">Транспорт</label>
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

            <div className="form-section">
              <label className="form-label">Город отправления</label>
              <input
                className="field-input"
                value={departureCity}
                onChange={(e) => setDepartureCity(e.target.value)}
                placeholder="Введите город отправления"
                required
              />
            </div>

            <div className="form-section params-span-2">
              <label className="form-label">Предпочтения</label>
              <InterestBubbles value={preferences} onChange={setPreferences} />
            </div>

            <div className="form-section params-span-2">
              <label className="form-label">Дополнительные пожелания</label>
              <textarea
                className="field-input"
                rows={3}
                value={freeTextWishes}
                onChange={(e) => setFreeTextWishes(e.target.value)}
                placeholder="Напишите пожелания к поездке..."
              />
            </div>
          </div>

          <button
            type="submit"
            className="btn-green btn-wide"
            disabled={loading === "regions"}
          >
            {loading === "regions" ? "Подбираем регионы..." : "Подобрать регионы"}
          </button>
        </form>
      )}

      {view === "regions" && (
        <div className="panel">
          <div className="route-topbar">
            <button
              type="button"
              className="icon-back"
              onClick={() => setView("params")}
              aria-label="Назад к параметрам"
            >
              ←
            </button>
            <h2 className="route-topbar-title">Регионы для поездки</h2>
            <span style={{ width: 40 }} />
          </div>
          <div className="section-subtitle" style={{ textAlign: "center" }}>
            Подобраны по вашим параметрам из базы данных
          </div>

          {regions.length === 0 ? (
            <div className="empty-state">Регионы не найдены.</div>
          ) : (
            <div className="cards-grid">
              {regions.map((reg) => (
                <div key={reg.id} className="item-card">
                  <div>
                    <div className="region-name">{reg.name}</div>
                    <p className="region-summary">{reg.summary}</p>
                    {reg.tags && reg.tags.length > 0 && (
                      <div className="tag-row">
                        {reg.tags.map((tag) => (
                          <span key={tag} className="tag-pill">
                            {tag}
                          </span>
                        ))}
                      </div>
                    )}
                    <div className="region-budget">
                      Ориентировочный бюджет от {reg.min_budget.toLocaleString("ru-RU")} ₽
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn-green"
                    onClick={() => handleChooseRegion(reg)}
                    disabled={loading === "variants"}
                  >
                    {loading === "variants" && selectedRegion?.id === reg.id
                      ? "Загрузка..."
                      : "Выбрать регион"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {view === "cities" && selectedRegion && (
        <div className="panel">
          <div className="route-topbar">
            <button
              type="button"
              className="icon-back"
              onClick={() => setView("regions")}
              aria-label="К регионам"
            >
              ←
            </button>
            <h2 className="route-topbar-title">{selectedRegion.name}</h2>
            <span style={{ width: 40 }} />
          </div>
          <div className="section-subtitle" style={{ textAlign: "center" }}>
            Выберите готовый вариант маршрута по городам
          </div>

          {cityVariants.length === 0 ? (
            <div className="empty-state">Для этого региона пока нет вариантов маршрута.</div>
          ) : (
            <div className="cards-grid">
              {cityVariants.map((v) => (
                <div key={v.id || v.title} className="item-card">
                  <div>
                    <div className="region-name">{v.title}</div>
                    <div className="cities-chain">
                      {v.cities_sequence.map((city, idx) => (
                        <React.Fragment key={`${city}-${idx}`}>
                          {idx > 0 && <span className="chain-arrow">→</span>}
                          <span className="city-chip">{city}</span>
                        </React.Fragment>
                      ))}
                    </div>
                    <p className="region-summary" style={{ marginBottom: 4 }}>
                      {v.description}
                    </p>
                    <div className="region-budget">
                      {v.days_count} дн. · ~{v.estimated_cost.toLocaleString("ru-RU")} ₽
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn-green"
                    onClick={() => handleChooseCityVariant(v)}
                    disabled={loading === "build"}
                  >
                    {loading === "build" ? "Строим маршрут..." : "Открыть маршрут"}
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {view === "route" && trip && (
        <div className="panel route-panel">
          <div className="route-sticky" ref={routeStickyRef}>
            <div className="route-topbar">
              <button
                type="button"
                className="icon-back"
                onClick={handleRouteBack}
                aria-label="Назад"
              >
                ←
              </button>
              <h2 className="route-topbar-title">Ваш маршрут</h2>
              <button
                type="button"
                className={`route-save-icon ${trip.is_saved ? "saved" : ""}`}
                title={trip.is_saved ? "Маршрут сохранён" : "Сохранить маршрут"}
                aria-label={trip.is_saved ? "Маршрут сохранён" : "Сохранить маршрут"}
                onClick={handleSaveTripToProfile}
                disabled={loading === "save" || trip.is_saved}
              >
                ✓
              </button>
            </div>

            <div
              className={`route-hero ${trip.cover_photo_url ? "has-photo" : ""}`}
              style={heroStyle}
            >
              <div className="route-hero-body">
                <div className="route-hero-main">
                  <div className="route-hero-kicker">Маршрут по региону</div>
                  <div className="route-hero-region">{trip.region_name}</div>
                  <div className="route-hero-title">{trip.title}</div>
                </div>
                <div className="route-hero-side">
                  <div className="route-hero-dates">
                    {formatRange(trip.start_date, trip.end_date)}
                  </div>
                  <div className="route-hero-meta">
                    <span>📍 {trip.departure_city}</span>
                    <span>₽ {trip.total_cost.toLocaleString("ru-RU")} руб.</span>
                    <span>🗓 {trip.days_count} дн.</span>
                  </div>
                </div>
              </div>
            </div>

            <div className="route-tabs">
              <button
                type="button"
                className={tab === "list" ? "active" : ""}
                onClick={() => handleTabChange("list")}
              >
                Список
              </button>
              <button
                type="button"
                className={tab === "map" ? "active" : ""}
                onClick={() => handleTabChange("map")}
              >
                Карта
              </button>
            </div>
          </div>

          {tab === "list" ? (
            <>
              <div className="day-pills">
                {trip.days.map((d) => (
                  <button
                    key={d.day_number}
                    type="button"
                    title={formatDayLabel(d.day_date)}
                    className={`day-pill ${
                      d.day_number === selectedDayNum ? "active" : ""
                    }`}
                    onClick={() => handleDayPillClick(d.day_number)}
                  >
                    {d.day_number}
                  </button>
                ))}
              </div>

              <div className="days-stack">
                {trip.days.map((d) => (
                  <div key={d.day_number} id={`day-card-${d.day_number}`} className="day-anchor">
                    {editingDay && editingDay.day_number === d.day_number ? (
                      <DayEditorPanel
                        day={editingDay}
                        onApplyToTrip={handleDayChangesSaved}
                        onCancel={() => setEditingDayNum(null)}
                      />
                    ) : (
                      <div
                        className={`day-card ${
                          selectedDayNum === d.day_number ? "day-card-selected" : ""
                        }`}
                      >
                        <div className="day-card-head">
                          <span className="day-circle">{d.day_number}</span>
                          <div className="day-head-info">
                            <div className="day-head-date">{formatDayLabel(d.day_date)}</div>
                            <div className="day-head-title">
                              {d.day_title} · {d.stops.length} активн.
                            </div>
                          </div>
                          <button
                            type="button"
                            className="edit-day-btn"
                            title="Редактировать день"
                            onClick={() => {
                              if (!user) {
                                setPendingEditDay(d.day_number);
                                setError(null);
                                setView("auth");
                                return;
                              }
                              setEditingDayNum(d.day_number);
                            }}
                          >
                            ✎
                          </button>
                        </div>

                        {d.stops.length === 0 ? (
                          <div className="empty-state">В этот день нет активностей.</div>
                        ) : (
                          d.stops.map((s) => (
                            <div
                              key={s.stop_id}
                              className={`stop-row ${s.is_replaced ? "stop-replaced" : ""}`}
                            >
                              <div className="stop-time">
                                {s.start_time}
                                {s.end_time && (
                                  <span className="stop-time-end">{s.end_time}</span>
                                )}
                              </div>
                              <StopVisual stop={s} />
                              <div className="stop-body">
                                <div className="stop-title">{s.title}</div>
                                <div className="stop-addr">{s.address_text}</div>
                                <div className="stop-meta">
                                  {[
                                    s.city_name,
                                    formatDuration(s.visit_duration_minutes),
                                    s.visit_cost > 0
                                      ? `${s.visit_cost.toLocaleString("ru-RU")} ₽`
                                      : "бесплатно",
                                  ]
                                    .filter(Boolean)
                                    .join(" · ")}
                                </div>
                                {(() => {
                                  const tags = getStopTags(s);
                                  if (tags.length === 0) return null;
                                  return (
                                    <div className="stop-tags">
                                      {tags.map((tag, idx) => (
                                        <span key={`${tag}-${idx}`} className="stop-tag">
                                          {tag}
                                        </span>
                                      ))}
                                    </div>
                                  );
                                })()}
                                {s.location_id && (
                                  <button
                                    type="button"
                                    className="stop-more-btn"
                                    onClick={() => setLocationId(s.location_id)}
                                  >
                                    Подробнее о локации →
                                  </button>
                                )}
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </>
          ) : (
            <MapTabView days={trip.days} activeDayNumber={activeDay?.day_number} />
          )}

          <div className="route-actions">
            {trip.is_saved && trip.trip_id && user && (
              <button
                type="button"
                className="btn-danger-soft"
                onClick={handleDeleteCurrentTrip}
                disabled={loading === "delete"}
              >
                {loading === "delete" ? "Удаляем..." : "Удалить маршрут"}
              </button>
            )}
            <button
              type="button"
              className={trip.is_saved ? "btn-saved" : "btn-green"}
              onClick={handleSaveTripToProfile}
              disabled={loading === "save" || trip.is_saved}
            >
              {loading === "save"
                ? "Сохраняем..."
                : trip.is_saved
                ? "✓ Маршрут сохранён"
                : "Сохранить маршрут"}
            </button>
          </div>
        </div>
      )}

      {view === "auth" && (
        <AuthModal
          onSuccess={handleAuthSuccess}
          onCancel={() => {
            setPendingSave(false);
            setPendingEditDay(null);
            setView(trip ? "route" : "welcome");
          }}
        />
      )}

      {view === "profile" && user && (
        <ProfileView
          user={user}
          onLogout={() => {
            setAuthToken(null);
            setUser(null);
            setTrip(null);
            setEditingDayNum(null);
            setError(null);
            setMessage(null);
            setView("welcome");
          }}
          onOpenTrip={handleOpenSavedTrip}
          onBackToPlanner={() => {
            setError(null);
            setMessage(null);
            setView("params");
          }}
        />
      )}

      {view === "notifications" && (
        <NotificationsEmptyView onBack={() => setView(user ? "profile" : "welcome")} />
      )}

      {locationId && (
        <LocationDetailModal locationId={locationId} onClose={() => setLocationId(null)} />
      )}

      {view === "route" && showScrollTop && (
        <button
          type="button"
          className="scroll-top-btn"
          onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
          aria-label="Наверх"
          title="Наверх"
        >
          ↑
        </button>
      )}

      <footer className="app-footer">
        <div className="footer-brand">
          <img
            src="/logo-wordmark.png"
            alt="ёжтур"
            className="footer-logo"
            draggable={false}
          />
        </div>
        <p>
          Ёжтур — умный планировщик путешествий по России. За минуту создаём детальный маршрут
          под ваш бюджет, даты и интересы.
        </p>
        <div className="footer-copy">© 2026 «Ёжтур»</div>
      </footer>
    </div>
  );
};
