-- 1. Туристические направления / макрорегионы (объединяют 1 или несколько субъектов РФ)
CREATE TABLE IF NOT EXISTS destinations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) UNIQUE NOT NULL,            -- например: 'Алтай', 'Байкал', 'Кавказские Минеральные Воды'
    included_subjects TEXT[] NOT NULL DEFAULT '{}', -- {'Республика Алтай', 'Алтайский край'}
    hub_city_name VARCHAR(100) NOT NULL,          -- опорный транспортный хаб для оценки билетов
    hub_code VARCHAR(20) NOT NULL,                -- IATA или код ж/д узла ('RGK', 'IKT', 'MRV')
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    avg_daily_cost INTEGER NOT NULL,              -- средний дневной расход (жильё + питание)
    min_days INTEGER NOT NULL DEFAULT 2,
    features TEXT[] NOT NULL DEFAULT '{}',        -- {'mountains'}, {'sea', 'mountains'}, {'lake'}
    best_months INTEGER[] NOT NULL DEFAULT '{1,2,3,4,5,6,7,8,9,10,11,12}',
    description TEXT NOT NULL
);

-- 2. Справочник категорий предпочтений
CREATE TABLE IF NOT EXISTS tags (
    id SERIAL PRIMARY KEY,
    slug VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL
);

-- 3. Веса категорий для направлений (для отбора топ-5 направлений)
CREATE TABLE IF NOT EXISTS destination_tags (
    destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    weight REAL NOT NULL DEFAULT 1.0 CHECK (weight >= 0 AND weight <= 1),
    PRIMARY KEY (destination_id, tag_id)
);

-- 4. Города и курортные зоны внутри направления
CREATE TABLE IF NOT EXISTS cities (
    id SERIAL PRIMARY KEY,
    destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE CASCADE,
    federal_subject VARCHAR(120) NOT NULL,        -- конкретный субъект РФ ('Республика Алтай' или 'Алтайский край')
    name VARCHAR(100) NOT NULL,
    station_code VARCHAR(20),
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    is_hub BOOLEAN NOT NULL DEFAULT FALSE,
    transfer_from_hub_min INTEGER NOT NULL DEFAULT 0,
    transfer_from_hub_cost INTEGER NOT NULL DEFAULT 0,
    avg_daily_cost INTEGER NOT NULL,
    description TEXT NOT NULL
);

-- 5. Достопримечательности и активности в городах
CREATE TABLE IF NOT EXISTS pois (
    id SERIAL PRIMARY KEY,
    city_id INTEGER NOT NULL REFERENCES cities(id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    duration_min INTEGER NOT NULL DEFAULT 90,
    open_min INTEGER NOT NULL DEFAULT 540,        -- 09:00
    close_min INTEGER NOT NULL DEFAULT 1260,      -- 21:00
    cost INTEGER NOT NULL DEFAULT 0,
    tag_slug VARCHAR(50) NOT NULL,
    rating REAL NOT NULL DEFAULT 4.5,
    description TEXT NOT NULL
);

-- 6. Таблица поездок (для модуля trips)
CREATE TABLE IF NOT EXISTS trips (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL,
    status VARCHAR(25) NOT NULL DEFAULT 'selecting_destination',
    origin_code VARCHAR(20) NOT NULL,
    transport VARCHAR(20) NOT NULL,
    date_start DATE NOT NULL,
    date_end DATE NOT NULL,
    total_budget INTEGER NOT NULL,
    selected_tags JSONB NOT NULL DEFAULT '[]'::jsonb,
    free_text TEXT,
    candidate_destinations JSONB NOT NULL DEFAULT '[]'::jsonb,
    destination_id INTEGER REFERENCES destinations(id) ON DELETE RESTRICT,
    title VARCHAR(150),
    road_cost INTEGER,
    route_plan JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_cities_destination_id ON cities(destination_id);
CREATE INDEX IF NOT EXISTS idx_pois_city_id ON pois(city_id);
CREATE INDEX IF NOT EXISTS idx_trips_user_id ON trips(user_id, created_at DESC);