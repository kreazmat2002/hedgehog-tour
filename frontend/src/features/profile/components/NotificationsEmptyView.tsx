import React from "react";

interface NotificationsEmptyViewProps {
  onBack: () => void;
}

export const NotificationsEmptyView: React.FC<NotificationsEmptyViewProps> = ({ onBack }) => {
  return (
    <div className="panel">
      <div className="route-topbar">
        <button type="button" className="icon-back" onClick={onBack} aria-label="Назад">
          ←
        </button>
        <h2 className="route-topbar-title">Уведомления</h2>
        <span style={{ width: 40 }} />
      </div>
      <div className="empty-state">
        <div style={{ fontSize: 36, marginBottom: 8 }}>🔔</div>
        Уведомлений пока нет.
      </div>
    </div>
  );
};
