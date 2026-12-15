CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS users (
    user_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    departure_city VARCHAR(150) DEFAULT 'Славгород',
    avatar_url TEXT DEFAULT '',
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    refresh_token_hash VARCHAR(255) NOT NULL,
    user_agent TEXT DEFAULT '',
    ip_address VARCHAR(64) DEFAULT '',
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS regions (
    region_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(150) UNIQUE NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    tags TEXT[] NOT NULL DEFAULT '{}',
    recommended_budget NUMERIC(12, 2) NOT NULL DEFAULT 50000
);

CREATE TABLE IF NOT EXISTS cities (
    city_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    region_id UUID NOT NULL REFERENCES regions(region_id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    latitude NUMERIC(9, 6),
    longitude NUMERIC(9, 6)
);

CREATE TABLE IF NOT EXISTS transport_types (
    transport_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(30) UNIQUE NOT NULL,
    name VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS interests (
    interest_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    icon_url TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS location_categories (
    category_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    location_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    category_id UUID REFERENCES location_categories(category_id) ON DELETE SET NULL,
    region_id UUID REFERENCES regions(region_id) ON DELETE SET NULL,
    city_id UUID REFERENCES cities(city_id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    city_name VARCHAR(150) NOT NULL DEFAULT '',
    region_name VARCHAR(150) NOT NULL DEFAULT '',
    address TEXT NOT NULL,
    visit_time_minutes INT NOT NULL DEFAULT 120,
    rating NUMERIC(3, 2) NOT NULL DEFAULT 4.80,
    cost NUMERIC(10, 2) NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS location_reviews (
    review_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    source VARCHAR(50) NOT NULL DEFAULT 'Ежтур',
    author_name VARCHAR(255) NOT NULL,
    rating SMALLINT NOT NULL DEFAULT 5,
    review_text TEXT NOT NULL,
    created_at VARCHAR(30) NOT NULL DEFAULT '15.05.2026'
);

CREATE TABLE IF NOT EXISTS location_features (
    feature_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL DEFAULT 'Совет',
    value VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS location_photos (
    photo_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    is_main BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS weather_slices (
    weather_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    forecast_date DATE NOT NULL,
    temperature NUMERIC(4, 1),
    condition VARCHAR(150) DEFAULT 'Ясно',
    is_accessible BOOLEAN NOT NULL DEFAULT TRUE,
    source VARCHAR(50) DEFAULT 'Meteo'
);

CREATE TABLE IF NOT EXISTS accommodation_options (
    accommodation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    location_id UUID REFERENCES locations(location_id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(30) NOT NULL DEFAULT 'Отель',
    price NUMERIC(10, 2) NOT NULL DEFAULT 4000,
    rating NUMERIC(3, 2) NOT NULL DEFAULT 4.70,
    booking_url TEXT DEFAULT '',
    is_available BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS trips (
    trip_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(user_id) ON DELETE SET NULL,
    region_id UUID REFERENCES regions(region_id) ON DELETE SET NULL,
    transport_id UUID REFERENCES transport_types(transport_id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    region_name VARCHAR(150) NOT NULL DEFAULT '',
    departure_city VARCHAR(150) NOT NULL DEFAULT '',
    transport_name VARCHAR(50) NOT NULL DEFAULT 'Автомобиль',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    days_count SMALLINT NOT NULL,
    budget NUMERIC(12, 2) NOT NULL,
    total_cost NUMERIC(12, 2) NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'saved',
    is_template BOOLEAN NOT NULL DEFAULT FALSE,
    ai_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS trip_accommodations (
    trip_accommodation_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    trip_id UUID NOT NULL REFERENCES trips(trip_id) ON DELETE CASCADE,
    accommodation_id UUID NOT NULL REFERENCES accommodation_options(accommodation_id) ON DELETE CASCADE,
    check_in DATE NOT NULL,
    check_out DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS trip_days (
    day_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    trip_id UUID NOT NULL REFERENCES trips(trip_id) ON DELETE CASCADE,
    day_number SMALLINT NOT NULL,
    day_date DATE NOT NULL,
    summary TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS day_activities (
    activity_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    day_id UUID NOT NULL REFERENCES trip_days(day_id) ON DELETE CASCADE,
    location_id UUID REFERENCES locations(location_id) ON DELETE SET NULL,
    custom_title VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    start_time VARCHAR(10) NOT NULL,
    end_time VARCHAR(10) NOT NULL,
    visit_time_minutes INT NOT NULL DEFAULT 60,
    order_index SMALLINT NOT NULL,
    cost NUMERIC(10, 2) NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    is_replaced BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS activity_alternatives (
    alternative_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    activity_id UUID NOT NULL REFERENCES day_activities(activity_id) ON DELETE CASCADE,
    location_id UUID NOT NULL REFERENCES locations(location_id) ON DELETE CASCADE,
    reason VARCHAR(50) DEFAULT 'Альтернатива в том же районе',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS generation_params (
    param_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(user_id) ON DELETE SET NULL,
    trip_id UUID REFERENCES trips(trip_id) ON DELETE SET NULL,
    budget NUMERIC(12, 2) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    departure_city_id UUID REFERENCES cities(city_id) ON DELETE SET NULL,
    transport_id UUID REFERENCES transport_types(transport_id) ON DELETE SET NULL,
    free_text TEXT DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS param_preferences (
    param_id UUID NOT NULL REFERENCES generation_params(param_id) ON DELETE CASCADE,
    interest_id UUID NOT NULL REFERENCES interests(interest_id) ON DELETE CASCADE,
    details JSONB NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (param_id, interest_id)
);

CREATE TABLE IF NOT EXISTS ai_module_requests (
    request_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    trip_id UUID REFERENCES trips(trip_id) ON DELETE SET NULL,
    user_id UUID REFERENCES users(user_id) ON DELETE SET NULL,
    request_type VARCHAR(30) NOT NULL,
    request_body JSONB NOT NULL DEFAULT '{}'::jsonb,
    response_body JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(20) NOT NULL DEFAULT 'ok',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS trip_change_history (
    history_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    trip_id UUID NOT NULL REFERENCES trips(trip_id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(user_id) ON DELETE SET NULL,
    action VARCHAR(50) NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Дополнительные справочники из ветки main (с UUID для совместимости с regions/cities)
CREATE TABLE IF NOT EXISTS destinations (
    destination_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    region_id UUID REFERENCES regions(region_id) ON DELETE SET NULL,
    name VARCHAR(120) UNIQUE NOT NULL,
    included_subjects TEXT[] NOT NULL DEFAULT '{}',
    hub_city_name VARCHAR(100) NOT NULL DEFAULT '',
    hub_code VARCHAR(20) NOT NULL DEFAULT '',
    lat DOUBLE PRECISION NOT NULL DEFAULT 0,
    lon DOUBLE PRECISION NOT NULL DEFAULT 0,
    avg_daily_cost INTEGER NOT NULL DEFAULT 4000,
    min_days INTEGER NOT NULL DEFAULT 2,
    features TEXT[] NOT NULL DEFAULT '{}',
    best_months INTEGER[] NOT NULL DEFAULT '{1,2,3,4,5,6,7,8,9,10,11,12}',
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS tags (
    tag_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS destination_tags (
    destination_id UUID NOT NULL REFERENCES destinations(destination_id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(tag_id) ON DELETE CASCADE,
    weight REAL NOT NULL DEFAULT 1.0 CHECK (weight >= 0 AND weight <= 1),
    PRIMARY KEY (destination_id, tag_id)
);

CREATE TABLE IF NOT EXISTS pois (
    poi_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city_id UUID NOT NULL REFERENCES cities(city_id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    lat DOUBLE PRECISION NOT NULL DEFAULT 0,
    lon DOUBLE PRECISION NOT NULL DEFAULT 0,
    duration_min INTEGER NOT NULL DEFAULT 90,
    open_min INTEGER NOT NULL DEFAULT 540,
    close_min INTEGER NOT NULL DEFAULT 1260,
    cost INTEGER NOT NULL DEFAULT 0,
    tag_slug VARCHAR(50) NOT NULL DEFAULT '',
    rating REAL NOT NULL DEFAULT 4.5,
    description TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_cities_region_id ON cities(region_id);
CREATE INDEX IF NOT EXISTS idx_locations_city_id ON locations(city_id);
CREATE INDEX IF NOT EXISTS idx_trips_user_id ON trips(user_id, created_at DESC);