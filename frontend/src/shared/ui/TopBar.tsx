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
    <header className="topbar">
      <button type="button" className="brand-btn" onClick={onHome} aria-label="Ёжтур — на главную">
        <img
          src="/logo-wordmark.png"
          alt="ёжтур"
          className="brand-logo-wordmark"
          draggable={false}
        />
      </button>

      <div className="topbar-actions">
        <button
          type="button"
          className="icon-btn"
          onClick={onNotifications}
          aria-label="Уведомления"
          title="Уведомления"
        >
          🔔
        </button>
        <button
          type="button"
          className={userFullName ? "btn-green btn-sm" : "btn-plain"}
          onClick={onAuthOrProfile}
        >
          {userFullName ? `Профиль · ${userFullName.split(" ")[0]}` : "Войти"}
        </button>
      </div>
    </header>
  );
};
