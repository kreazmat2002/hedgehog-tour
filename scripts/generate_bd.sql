-- 1. Регионы (туристические направления)
CREATE TABLE regions (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) UNIQUE NOT NULL,        -- 'Республика Алтай', 'Краснодарский край'
    hub_city_name VARCHAR(100) NOT NULL,      -- 'Горно-Алтайск', 'Сочи'
    hub_code VARCHAR(20) NOT NULL,            -- IATA / код станции главного хаба для API билетов
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    avg_daily_cost INTEGER NOT NULL,          -- средний расход на жильё и еду в сутки
    min_days INTEGER NOT NULL DEFAULT 2,      -- минимальная длительность поездки
    features TEXT[] DEFAULT '{}',             -- {'mountains'}, {'sea', 'mountains'}, {'lake'}
    best_months INTEGER[] DEFAULT '{1,2,3,4,5,6,7,8,9,10,11,12}',
    description TEXT
);

-- 2. Справочник категорий предпочтений
CREATE TABLE tags (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(50) UNIQUE NOT NULL,         -- 'nature', 'history', 'gastro', 'active', 'relax'
    name VARCHAR(100) NOT NULL
);

-- 3. Веса категорий для регионов (для Этапа 1)
CREATE TABLE region_tags (
    region_id INTEGER REFERENCES regions(id) ON DELETE CASCADE,
    tag_id INTEGER REFERENCES tags(id) ON DELETE CASCADE,
    weight REAL NOT NULL DEFAULT 1.0,
    PRIMARY KEY (region_id, tag_id)
);

-- 4. Города и курортные зоны внутри региона (для Этапа 2)
CREATE TABLE cities (
    id SERIAL PRIMARY KEY,
    region_id INTEGER NOT NULL REFERENCES regions(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    station_code VARCHAR(20),                 -- код станции/аэропорта города (если есть)
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    is_regional_hub BOOLEAN DEFAULT FALSE,
    transfer_from_hub_min INTEGER DEFAULT 0,  -- время трансфера от хаба региона
    transfer_from_hub_cost INTEGER DEFAULT 0, -- стоимость трансфера от хаба региона
    avg_daily_cost INTEGER NOT NULL,
    description TEXT
);

-- 5. Достопримечательности и активности в городах (для OR-Tools)
CREATE TABLE pois (
    id SERIAL PRIMARY KEY,
    city_id INTEGER NOT NULL REFERENCES cities(id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    duration_min INTEGER NOT NULL DEFAULT 90,
    open_min INTEGER NOT NULL DEFAULT 540,    -- 09:00
    close_min INTEGER NOT NULL DEFAULT 1260,  -- 21:00
    cost INTEGER NOT NULL DEFAULT 0,
    tag_slug VARCHAR(50),
    description TEXT
);

CREATE INDEX idx_cities_region_id ON cities(region_id);
CREATE INDEX idx_pois_city_id ON pois(city_id);