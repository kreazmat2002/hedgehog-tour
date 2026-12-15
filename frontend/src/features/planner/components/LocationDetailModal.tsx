import React, { useEffect, useState } from "react";
import { apiRequest } from "../../../shared/api/httpClient";

interface LocationReview {
  review_id: string;
  author_name: string;
  comment_text: string;
  review_date: string;
}

interface LocationAlternative {
  location_id: string;
  city_name: string;
  title: string;
  category_label: string;
  address_text: string;
  visit_duration_minutes: number;
  visit_cost: number;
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
  alternatives: LocationAlternative[];
}

interface LocationDetailModalProps {
  locationId: string;
  onClose: () => void;
}

function formatDuration(minutes: number): string {
  const total = Math.max(0, Math.round(Number(minutes) || 0));
  const hours = Math.floor(total / 60);
  const mins = total % 60;
  if (hours && mins) return `${hours} ч ${mins} мин`;
  if (hours) return `${hours} ч`;
  return `${mins} мин`;
}

export const LocationDetailModal: React.FC<LocationDetailModalProps> = ({
  locationId,
  onClose,
}) => {
  const [data, setData] = useState<LocationDetails | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [photoFailed, setPhotoFailed] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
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

  const photoSrc = data?.photo_url || data?.photos?.[0] || null;

  return (
    <div
      className="modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={data?.title || "Карточка локации"}
      onClick={onClose}
    >
      <div className="modal-card location-modal" onClick={(event) => event.stopPropagation()}>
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

            <div className="location-modal-body">
              <div className="location-modal-top">
                <div>
                  <div className="location-modal-kicker">
                    {[data.city_name, data.category_label].filter(Boolean).join(" · ") ||
                      "Локация маршрута"}
                  </div>
                  <h2 className="location-modal-title">{data.title}</h2>
                </div>
                {data.rating > 0 && (
                  <div className="location-rating" title="Рейтинг локации">
                    ★ {data.rating.toFixed(1)}
                  </div>
                )}
              </div>

              {data.address_text && <div className="location-address">📍 {data.address_text}</div>}

              <div className="location-meta-grid">
                <div className="location-meta-item">
                  <span>Время посещения</span>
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
                <div className="location-meta-item">
                  <span>Город</span>
                  <b>{data.city_name || "—"}</b>
                </div>
              </div>

              <p className="location-description">
                {data.description || "Описание этой локации пока не заполнено в базе данных."}
              </p>

              {data.features.length > 0 && (
                <>
                  <div className="location-section-title">Особенности</div>
                  <div className="location-features">
                    {data.features.map((feature, idx) => (
                      <span key={`${feature}-${idx}`} className="location-feature-chip">
                        {feature}
                      </span>
                    ))}
                  </div>
                </>
              )}

              {data.reviews.length > 0 && (
                <>
                  <div className="location-section-title">Отзывы путешественников</div>
                  <div className="location-reviews">
                    {data.reviews.map((review) => (
                      <div key={review.review_id} className="location-review">
                        <div className="location-review-head">
                          <b>{review.author_name}</b>
                          <span>{review.review_date}</span>
                        </div>
                        <div>{review.comment_text}</div>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {data.alternatives.length > 0 && (
                <>
                  <div className="location-section-title">Другие локации региона</div>
                  <div className="location-alt-list">
                    {data.alternatives.map((alt) => (
                      <div key={alt.location_id} className="location-alt">
                        <span>
                          <b>{alt.title}</b>
                          {alt.city_name ? ` · ${alt.city_name}` : ""}
                        </span>
                        <span className="location-alt-meta">
                          {formatDuration(alt.visit_duration_minutes)} ·{" "}
                          {alt.visit_cost > 0
                            ? `${alt.visit_cost.toLocaleString("ru-RU")} ₽`
                            : "бесплатно"}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
};
