import React from "react";

interface NotificationsEmptyViewProps {
  onBack: () => void;
}

export const NotificationsEmptyView: React.FC<NotificationsEmptyViewProps> = ({ onBack }) => {
  return (
    <div className="panel">
      <div className="header-bar" style={{ marginBottom: 12 }}>
        <h2 style={{ margin: 0 }}>Уведомления</h2>
        <button type="button" className="btn-light" onClick={onBack}>
          Назад
        </button>
      </div>
      <div style={{ padding: "28px 12px", textAlign: "center", color: "var(--text-muted)" }}>
        Уведомлений пока нет.
      </div>
    </div>
  );
};