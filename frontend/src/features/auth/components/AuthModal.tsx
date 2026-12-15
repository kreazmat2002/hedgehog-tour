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
              body: JSON.stringify({ email, password }),
            })
          : await apiRequest<AuthResponse>("/api/auth/register", {
              method: "POST",
              body: JSON.stringify({
                full_name: fullName,
                email,
                password,
                default_departure_city: city,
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

  return (
    <div className="panel">
      <div className="header-bar" style={{ marginBottom: 12 }}>
        <h2 style={{ margin: 0 }}>{mode === "login" ? "Вход" : "Регистрация"}</h2>
        <button type="button" className="btn-light" onClick={onCancel}>
          Назад
        </button>
      </div>

      <div className="chip-row" style={{ marginBottom: 14 }}>
        <button
          type="button"
          className={mode === "login" ? "btn-green" : "btn-light"}
          onClick={() => setMode("login")}
        >
          Войти
        </button>
        <button
          type="button"
          className={mode === "register" ? "btn-green" : "btn-light"}
          onClick={() => setMode("register")}
        >
          Создать аккаунт
        </button>
      </div>

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: 10 }}>
        {mode === "register" && (
          <>
            <input
              className="field-input"
              placeholder="Имя"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
            />
            <input
              className="field-input"
              placeholder="Город отправления по умолчанию"
              value={city}
              onChange={(e) => setCity(e.target.value)}
            />
          </>
        )}
        <input
          className="field-input"
          type="email"
          placeholder="E-mail"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          className="field-input"
          type="password"
          placeholder="Пароль"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        {error && <div style={{ color: "#c62828", fontSize: 13 }}>{error}</div>}
        <button type="submit" className="btn-green" disabled={loading}>
          {loading ? "Подождите..." : mode === "login" ? "Войти" : "Зарегистрироваться"}
        </button>
      </form>
    </div>
  );
};