import React, { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../../../shared/api/httpClient";

interface LocationReview {
  review_id: string;
  author_name: string;
  comment_text: string;
  review_date: string;
}

interface LocationDetails {
  location_id: string;
  region_id: string | null;
  city_name: string;
  title: string;
  category_label: string;
  address_text: string;
  description: string;
  visit_duration_minutes: number;
  visit_cost: number;
  rating: number;
  photo_url: string | null;
  photos: string[];
  reviews: LocationReview[];
  features: string[];
}

interface LocationDetailModalProps {
  locationId: string;
  onClose: () => void;
}

type LocationTab = "description" | "reviews" | "features";

function formatDuration(minutes: number): string {
  const total = Math.max(0, Math.round(Number(minutes) || 0));
  const hours = Math.floor(total / 60);
  const mins = total % 60;
  if (hours && mins) return `${hours} ч ${mins} мин`;
  if (hours) return `${hours} ч`;
  return `${mins} мин`;
}

function formatReviewDate(value: string): string {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return d.toLocaleDateString("ru-RU", { day: "numeric", month: "long", year: "numeric" });
}

export const LocationDetailModal: React.FC<LocationDetailModalProps> = ({
  locationId,
  onClose,
}) => {
  const [data, setData] = useState<LocationDetails | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<LocationTab>("description");
  const [photoIndex, setPhotoIndex] = useState(0);
  const [photoFailed, setPhotoFailed] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    setData(null);
    setActiveTab("description");
    setPhotoIndex(0);
    setPhotoFailed(false);
    apiRequest<LocationDetails>(`/api/trips/locations/${locationId}`)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Не удалось загрузить описание локации");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [locationId]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  const photos = useMemo(() => {
    if (!data) return [] as string[];
    const list = [...(data.photos || [])];
    if (data.photo_url && !list.includes(data.photo_url)) list.unshift(data.photo_url);
    return list;
  }, [data]);

  const photoSrc = photos[photoIndex] || null;

  const showPrevPhoto = () => {
    if (photos.length < 2) return;
    setPhotoFailed(false);
    setPhotoIndex((idx) => (idx - 1 + photos.length) % photos.length);
  };

  const showNextPhoto = () => {
    if (photos.length < 2) return;
    setPhotoFailed(false);
    setPhotoIndex((idx) => (idx + 1) % photos.length);
  };

  const tabs: Array<{ id: LocationTab; label: string; count?: number }> = [
    { id: "description", label: "Описание" },
    { id: "reviews", label: "Отзывы", count: data?.reviews.length },
    { id: "features", label: "Особенности", count: data?.features.length },
  ];

  return (
    <div
      className="modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={data?.title || "Карточка локации"}
      onClick={onClose}
    >
      <div
        className="modal-card location-modal"
        onClick={(event) => event.stopPropagation()}
      >
        <button type="button" className="modal-close" onClick={onClose} aria-label="Закрыть">
          ×
        </button>

        {loading && <div className="modal-state">Загружаем карточку локации...</div>}

        {!loading && error && (
          <div className="modal-state">
            <div className="error-box">{error}</div>
            <button type="button" className="btn-light" onClick={onClose}>
              Закрыть
            </button>
          </div>
        )}

        {!loading && !error && data && (
          <>
            <div className="location-modal-header">
              <div className="location-modal-kicker">
                {[data.city_name, data.category_label].filter(Boolean).join(" · ") ||
                  "Локация маршрута"}
              </div>
              <h2 className="location-modal-title">{data.title}</h2>
            </div>

            <div className="location-photo-carousel">
              {photoSrc && !photoFailed ? (
                <img
                  className="location-modal-photo"
                  src={photoSrc}
                  alt={data.title}
                  onError={() => setPhotoFailed(true)}
                />
              ) : (
                <div className="location-modal-photo location-photo-placeholder">
                  <span aria-hidden="true">🏞</span>
                  <span>Фото локации скоро появится</span>
                </div>
              )}

              {photos.length > 1 && (
                <>
                  <button
                    type="button"
                    className="location-photo-arrow location-photo-arrow-left"
                    onClick={showPrevPhoto}
                    aria-label="Предыдущее фото"
                  >
                    ‹
                  </button>
                  <button
                    type="button"
                    className="location-photo-arrow location-photo-arrow-right"
                    onClick={showNextPhoto}
                    aria-label="Следующее фото"
                  >
                    ›
                  </button>
                  <div className="location-photo-counter">
                    {photoIndex + 1} / {photos.length}
                  </div>
                </>
              )}
            </div>

            <div className="location-tabs" role="tablist" aria-label="Разделы карточки локации">
              {tabs.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === t.id}
                  className={`location-tab ${activeTab === t.id ? "active" : ""}`}
                  onClick={() => setActiveTab(t.id)}
                >
                  {t.label}
                  {typeof t.count === "number" && t.count > 0 && (
                    <span className="location-tab-count">{t.count}</span>
                  )}
                </button>
              ))}
            </div>

            <div className="location-modal-body">
              {activeTab === "description" && (
                <div className="location-tab-panel" role="tabpanel">
                  <p className="location-description">
                    {data.description ||
                      "Описание этой локации пока не заполнено в базе данных."}
                  </p>

                  {data.address_text && (
                    <div className="location-address">📍 {data.address_text}</div>
                  )}

                  <div className="location-meta-grid">
                    <div className="location-meta-item">
                      <span>Рейтинг</span>
                      <b>
                        {data.rating > 0 ? (
                          <>
                            {data.rating.toFixed(1)} <span className="location-star">★</span>
                          </>
                        ) : (
                          "—"
                        )}
                      </b>
                    </div>
                    <div className="location-meta-item">
                      <span>Тип</span>
                      <b>{data.category_label || data.city_name || "—"}</b>
                    </div>
                    <div className="location-meta-item">
                      <span>Время</span>
                      <b>{formatDuration(data.visit_duration_minutes)}</b>
                    </div>
                    <div className="location-meta-item">
                      <span>Стоимость</span>
                      <b>
                        {data.visit_cost > 0
                          ? `${data.visit_cost.toLocaleString("ru-RU")} ₽`
                          : "Бесплатно"}
                      </b>
                    </div>
                  </div>
                </div>
              )}

              {activeTab === "reviews" && (
                <div className="location-tab-panel" role="tabpanel">
                  {data.reviews.length === 0 ? (
                    <div className="location-empty">Отзывов об этой локации пока нет.</div>
                  ) : (
                    <div className="location-reviews">
                      {data.reviews.map((review) => (
                        <div key={review.review_id} className="location-review">
                          <div className="location-review-head">
                            <b>{review.author_name}</b>
                            <span>{formatReviewDate(review.review_date)}</span>
                          </div>
                          <div>{review.comment_text}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {activeTab === "features" && (
                <div className="location-tab-panel" role="tabpanel">
                  {data.features.length === 0 ? (
                    <div className="location-empty">Особенности этой локации пока не указаны.</div>
                  ) : (
                    <div className="location-feature-list">
                      {data.features.map((feature, idx) => {
                        const sep = feature.indexOf(":");
                        const hasTitle = sep > 0 && sep < 40;
                        const title = hasTitle ? feature.slice(0, sep).trim() : "";
                        const text = hasTitle ? feature.slice(sep + 1).trim() : feature;
                        return (
                          <div key={`${feature}-${idx}`} className="location-feature-item">
                            {title && <b>{title}</b>}
                            <span>{text}</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
};
