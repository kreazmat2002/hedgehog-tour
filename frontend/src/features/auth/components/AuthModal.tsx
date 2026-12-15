import React, { useState } from "react";
import { apiRequest, setAuthToken } from "../../../shared/api/httpClient";
import { AuthResponse, UserProfile } from "../types/auth.types";

interface AuthModalProps {
  onSuccess: (user: UserProfile) => void;
  onCancel: () => void;
}

export const AuthModal: React.FC<AuthModalProps> = ({ onSuccess, onCancel }) => {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [city, setCity] = useState("Славгород");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res =
        mode === "login"
          ? await apiRequest<AuthResponse>("/api/auth/login", {
              method: "POST",
              body: JSON.stringify({ email: email.trim(), password }),
            })
          : await apiRequest<AuthResponse>("/api/auth/register", {
              method: "POST",
              body: JSON.stringify({
                full_name: fullName.trim(),
                email: email.trim(),
                password,
                default_departure_city: city.trim() || "Славгород",
              }),
            });
      setAuthToken(res.token);
      onSuccess(res.user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ошибка авторизации");
    } finally {
      setLoading(false);
    }
  };

  const switchMode = (next: "login" | "register") => {
    setMode(next);
    setError(null);
  };

  return (
    <div className="panel auth-card">
      <div className="auth-top">
        <button type="button" className="icon-back" onClick={onCancel} aria-label="Назад">
          ←
        </button>
        <div className="auth-logo">
          <img
            src="/logo-full.png"
            alt="Ёжтур"
            className="auth-logo-img"
            draggable={false}
          />
        </div>
      </div>

      <div className="auth-tagline">Умный планировщик детальных путешествий</div>
      <h2 className="auth-heading">{mode === "login" ? "Вход" : "Создать аккаунт"}</h2>

      <form onSubmit={handleSubmit} className="auth-form">
        {mode === "register" && (
          <>
            <div className="input-with-icon">
              <span className="input-icon">👤</span>
              <input
                className="field-input"
                placeholder="Имя"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="input-with-icon">
              <span className="input-icon">🏙</span>
              <input
                className="field-input"
                placeholder="Город отправления по умолчанию"
                value={city}
                onChange={(e) => setCity(e.target.value)}
              />
            </div>
          </>
        )}
        <div className="input-with-icon">
          <span className="input-icon">✉</span>
          <input
            className="field-input"
            type="email"
            placeholder="your@email.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>
        <div className="input-with-icon">
          <span className="input-icon">🔒</span>
          <input
            className="field-input"
            type="password"
            placeholder="Введите пароль"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={mode === "register" ? 6 : undefined}
          />
        </div>

        {error && <div className="error-box">{error}</div>}

        <button type="submit" className="btn-green auth-submit" disabled={loading}>
          {loading ? "Подождите..." : mode === "login" ? "Войти" : "Зарегистрироваться"}
        </button>
      </form>

      <div className="auth-footer">
        {mode === "login" ? (
          <>
            Нет аккаунта?{" "}
            <button type="button" className="link-btn" onClick={() => switchMode("register")}>
              Зарегистрироваться
            </button>
          </>
        ) : (
          <>
            Уже есть аккаунт?{" "}
            <button type="button" className="link-btn" onClick={() => switchMode("login")}>
              Войти
            </button>
          </>
        )}
      </div>
    </div>
  );
};
