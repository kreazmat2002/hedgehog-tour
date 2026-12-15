import React, { useEffect, useRef, useState } from "react";

const BUBBLE_CATEGORIES: Record<string, string[]> = {
  "Море": ["Купаться", "Катер / судно", "Только с берега", "Комбинированно"],
  "Горы": ["Виды и смотровые", "Лёгкий трекинг", "Сложные подъёмы", "Подъёмники"],
  "Озёра и реки": ["Купание", "Катер / сап", "К водопадам", "Спокойный берег"],
  "Природа и лес": ["Экотропы", "Малолюдные места", "Палатки / домики"],
  "История": ["Музеи и усадьбы", "Архитектура", "Необычные места"],
  "Еда": ["Местная кухня", "Кофейни и стритфуд", "Фермы / винодельни"],
  "Активности и спорт": ["Экстрим и сплавы", "Спорт", "Умеренный темп"],
  "Отдых и релакс": ["Термы и бани", "Медленный темп", "Фотолокации"],
};

interface InterestBubblesProps {
  value: Record<string, string[]>;
  onChange: (next: Record<string, string[]>) => void;
}

export const InterestBubbles: React.FC<InterestBubblesProps> = ({ value, onChange }) => {
  const [openCat, setOpenCat] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const handleOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpenCat(null);
      }
    };
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const toggleSubOption = (category: string, sub: string) => {
    const cur = value[category] || [];
    const nextList = cur.includes(sub) ? cur.filter((x) => x !== sub) : [...cur, sub];
    const updated = { ...value };
    if (nextList.length === 0) {
      delete updated[category];
    } else {
      updated[category] = nextList;
    }
    onChange(updated);
  };

  return (
    <div ref={containerRef}>
      <div className="chip-row">
        {Object.keys(BUBBLE_CATEGORIES).map((cat) => {
          const picked = value[cat] || [];
          const isOpen = openCat === cat;
          const active = picked.length > 0 || isOpen;
          return (
            <button
              key={cat}
              type="button"
              className={`bubble-btn ${active ? "active" : ""}`}
              onClick={() => setOpenCat(isOpen ? null : cat)}
            >
              {cat}
              {picked.length > 0 ? ` · ${picked.length}` : ""} ▾
            </button>
          );
        })}
      </div>

      {openCat && (
        <div className="sub-popover">
          <div className="header-bar" style={{ marginBottom: 8 }}>
            <strong>{openCat}</strong>
            <button
              type="button"
              className="btn-light"
              style={{ padding: "4px 10px", fontSize: 12 }}
              onClick={() => setOpenCat(null)}
            >
              Свернуть
            </button>
          </div>
          <div className="chip-row">
            {BUBBLE_CATEGORIES[openCat].map((sub) => {
              const selected = (value[openCat] || []).includes(sub);
              return (
                <button
                  key={sub}
                  type="button"
                  className={`option-chip ${selected ? "selected" : ""}`}
                  onClick={() => toggleSubOption(openCat, sub)}
                >
                  {selected ? "✓ " : ""}
                  {sub}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};