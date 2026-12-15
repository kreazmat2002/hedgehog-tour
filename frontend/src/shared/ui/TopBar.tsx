import React from "react";

interface TopBarProps {
  userFullName: string | null;
  onHome: () => void;
  onAuthOrProfile: () => void;
  onNotifications: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  userFullName,
  onHome,
  onAuthOrProfile,
  onNotifications,
}) => {
  return (
    <header className="panel header-bar">
      <button type="button" className="brand-btn" onClick={onHome}>
        <span className="brand-badge">🦔</span>
        <span>Ёжтур</span>
      </button>

      <div className="chip-row">
        <button
          type="button"
          className="btn-light"
          onClick={onNotifications}
          aria-label="Уведомления"
          title="Уведомления"
        >
          🔔
        </button>
        <button type="button" className="btn-green" onClick={onAuthOrProfile}>
          {userFullName ? `Профиль · ${userFullName}` : "Войти"}
        </button>
      </div>
    </header>
  );
};