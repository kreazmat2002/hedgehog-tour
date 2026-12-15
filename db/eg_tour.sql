--
-- PostgreSQL database dump
--

\restrict XYwefUye25THm8F3Fd5iXspWAtS963OO6vGsRV3yTPWorcp8qkCeLqFJlhif9bj

-- Dumped from database version 18.0
-- Dumped by pg_dump version 18.0

-- Started on 2026-12-15 18:08:01

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 2 (class 3079 OID 17261)
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- TOC entry 5168 (class 0 OID 0)
-- Dependencies: 2
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 232 (class 1259 OID 17502)
-- Name: accommodation_options; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.accommodation_options (
    accommodation_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    location_id uuid,
    name character varying(255) NOT NULL,
    type character varying(30) DEFAULT 'Отель'::character varying NOT NULL,
    price numeric(10,2) DEFAULT 4000 NOT NULL,
    rating numeric(3,2) DEFAULT 4.70 NOT NULL,
    booking_url text DEFAULT ''::text,
    is_available boolean DEFAULT true NOT NULL
);


ALTER TABLE public.accommodation_options OWNER TO postgres;

--
-- TOC entry 237 (class 1259 OID 17645)
-- Name: activity_alternatives; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.activity_alternatives (
    alternative_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    activity_id uuid NOT NULL,
    location_id uuid NOT NULL,
    reason character varying(50) DEFAULT 'Альтернатива в том же районе'::character varying,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.activity_alternatives OWNER TO postgres;

--
-- TOC entry 240 (class 1259 OID 17725)
-- Name: ai_module_requests; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.ai_module_requests (
    request_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    trip_id uuid,
    user_id uuid,
    request_type character varying(30) NOT NULL,
    request_body jsonb DEFAULT '{}'::jsonb NOT NULL,
    response_body jsonb DEFAULT '{}'::jsonb NOT NULL,
    status character varying(20) DEFAULT 'ok'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.ai_module_requests OWNER TO postgres;

--
-- TOC entry 223 (class 1259 OID 17335)
-- Name: cities; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.cities (
    city_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    region_id uuid NOT NULL,
    name character varying(150) NOT NULL,
    latitude numeric(9,6),
    longitude numeric(9,6)
);


ALTER TABLE public.cities OWNER TO postgres;

--
-- TOC entry 236 (class 1259 OID 17613)
-- Name: day_activities; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.day_activities (
    activity_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    day_id uuid NOT NULL,
    location_id uuid,
    custom_title character varying(255) NOT NULL,
    address text NOT NULL,
    start_time character varying(10) NOT NULL,
    end_time character varying(10) NOT NULL,
    visit_time_minutes integer DEFAULT 60 NOT NULL,
    order_index smallint NOT NULL,
    cost numeric(10,2) DEFAULT 0 NOT NULL,
    notes text DEFAULT ''::text,
    is_replaced boolean DEFAULT false NOT NULL
);


ALTER TABLE public.day_activities OWNER TO postgres;

--
-- TOC entry 238 (class 1259 OID 17667)
-- Name: generation_params; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.generation_params (
    param_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    user_id uuid,
    trip_id uuid,
    budget numeric(12,2) NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    departure_city_id uuid,
    transport_id uuid,
    free_text text DEFAULT ''::text,
    status character varying(20) DEFAULT 'completed'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.generation_params OWNER TO postgres;

--
-- TOC entry 225 (class 1259 OID 17360)
-- Name: interests; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.interests (
    interest_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(100) NOT NULL,
    icon_url text DEFAULT ''::text
);


ALTER TABLE public.interests OWNER TO postgres;

--
-- TOC entry 226 (class 1259 OID 17374)
-- Name: location_categories; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.location_categories (
    category_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(100) NOT NULL
);


ALTER TABLE public.location_categories OWNER TO postgres;

--
-- TOC entry 229 (class 1259 OID 17450)
-- Name: location_features; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.location_features (
    feature_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    location_id uuid NOT NULL,
    name character varying(100) DEFAULT 'Совет'::character varying NOT NULL,
    value character varying(255) NOT NULL
);


ALTER TABLE public.location_features OWNER TO postgres;

--
-- TOC entry 230 (class 1259 OID 17466)
-- Name: location_photos; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.location_photos (
    photo_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    location_id uuid NOT NULL,
    url text NOT NULL,
    is_main boolean DEFAULT false NOT NULL
);


ALTER TABLE public.location_photos OWNER TO postgres;

--
-- TOC entry 228 (class 1259 OID 17427)
-- Name: location_reviews; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.location_reviews (
    review_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    location_id uuid NOT NULL,
    source character varying(50) DEFAULT 'Ежтур'::character varying NOT NULL,
    author_name character varying(255) NOT NULL,
    rating smallint DEFAULT 5 NOT NULL,
    review_text text NOT NULL,
    created_at character varying(30) DEFAULT '15.05.2026'::character varying NOT NULL
);


ALTER TABLE public.location_reviews OWNER TO postgres;

--
-- TOC entry 227 (class 1259 OID 17385)
-- Name: locations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.locations (
    location_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    category_id uuid,
    region_id uuid,
    city_id uuid,
    name character varying(255) NOT NULL,
    description text DEFAULT ''::text NOT NULL,
    city_name character varying(150) DEFAULT ''::character varying NOT NULL,
    region_name character varying(150) DEFAULT ''::character varying NOT NULL,
    address text NOT NULL,
    visit_time_minutes integer DEFAULT 120 NOT NULL,
    rating numeric(3,2) DEFAULT 4.80 NOT NULL,
    cost numeric(10,2) DEFAULT 0 NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.locations OWNER TO postgres;

--
-- TOC entry 242 (class 1259 OID 17778)
-- Name: notifications; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.notifications (
    notification_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    user_id uuid NOT NULL,
    title character varying(200) NOT NULL,
    message text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.notifications OWNER TO postgres;

--
-- TOC entry 239 (class 1259 OID 17704)
-- Name: param_preferences; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.param_preferences (
    param_id uuid NOT NULL,
    interest_id uuid NOT NULL,
    details jsonb DEFAULT '[]'::jsonb NOT NULL
);


ALTER TABLE public.param_preferences OWNER TO postgres;

--
-- TOC entry 222 (class 1259 OID 17317)
-- Name: regions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.regions (
    region_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    name character varying(150) NOT NULL,
    summary text DEFAULT ''::text NOT NULL,
    tags text[] DEFAULT '{}'::text[] NOT NULL,
    recommended_budget numeric(12,2) DEFAULT 50000 NOT NULL
);


ALTER TABLE public.regions OWNER TO postgres;

--
-- TOC entry 221 (class 1259 OID 17296)
-- Name: sessions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sessions (
    session_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    user_id uuid NOT NULL,
    refresh_token_hash character varying(255) NOT NULL,
    user_agent text DEFAULT ''::text,
    ip_address character varying(64) DEFAULT ''::character varying,
    expires_at timestamp with time zone NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.sessions OWNER TO postgres;

--
-- TOC entry 224 (class 1259 OID 17349)
-- Name: transport_types; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.transport_types (
    transport_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    code character varying(30) NOT NULL,
    name character varying(50) NOT NULL
);


ALTER TABLE public.transport_types OWNER TO postgres;

--
-- TOC entry 234 (class 1259 OID 17573)
-- Name: trip_accommodations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.trip_accommodations (
    trip_accommodation_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    trip_id uuid NOT NULL,
    accommodation_id uuid NOT NULL,
    check_in date NOT NULL,
    check_out date NOT NULL
);


ALTER TABLE public.trip_accommodations OWNER TO postgres;

--
-- TOC entry 241 (class 1259 OID 17753)
-- Name: trip_change_history; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.trip_change_history (
    history_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    trip_id uuid NOT NULL,
    user_id uuid,
    action character varying(50) NOT NULL,
    payload jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.trip_change_history OWNER TO postgres;

--
-- TOC entry 235 (class 1259 OID 17594)
-- Name: trip_days; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.trip_days (
    day_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    trip_id uuid NOT NULL,
    day_number smallint NOT NULL,
    day_date date NOT NULL,
    summary text DEFAULT ''::text NOT NULL
);


ALTER TABLE public.trip_days OWNER TO postgres;

--
-- TOC entry 233 (class 1259 OID 17526)
-- Name: trips; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.trips (
    trip_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    user_id uuid,
    region_id uuid,
    transport_id uuid,
    title character varying(255) NOT NULL,
    region_name character varying(150) DEFAULT ''::character varying NOT NULL,
    departure_city character varying(150) DEFAULT ''::character varying NOT NULL,
    transport_name character varying(50) DEFAULT 'Автомобиль'::character varying NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    days_count smallint NOT NULL,
    budget numeric(12,2) NOT NULL,
    total_cost numeric(12,2) DEFAULT 0 NOT NULL,
    status character varying(20) DEFAULT 'saved'::character varying NOT NULL,
    is_template boolean DEFAULT false NOT NULL,
    ai_payload jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.trips OWNER TO postgres;

--
-- TOC entry 220 (class 1259 OID 17272)
-- Name: users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users (
    user_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    email character varying(255) NOT NULL,
    password_hash character varying(255) NOT NULL,
    full_name character varying(150) NOT NULL,
    departure_city character varying(150) DEFAULT 'Славгород'::character varying,
    avatar_url text DEFAULT ''::text,
    role character varying(20) DEFAULT 'user'::character varying NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.users OWNER TO postgres;

--
-- TOC entry 231 (class 1259 OID 17484)
-- Name: weather_slices; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.weather_slices (
    weather_id uuid DEFAULT public.uuid_generate_v4() NOT NULL,
    location_id uuid NOT NULL,
    forecast_date date NOT NULL,
    temperature numeric(4,1),
    condition character varying(150) DEFAULT 'Ясно'::character varying,
    is_accessible boolean DEFAULT true NOT NULL,
    source character varying(50) DEFAULT 'Meteo'::character varying
);


ALTER TABLE public.weather_slices OWNER TO postgres;

--
-- TOC entry 5152 (class 0 OID 17502)
-- Dependencies: 232
-- Data for Name: accommodation_options; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.accommodation_options (accommodation_id, location_id, name, type, price, rating, booking_url, is_available) FROM stdin;
\.


--
-- TOC entry 5157 (class 0 OID 17645)
-- Dependencies: 237
-- Data for Name: activity_alternatives; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.activity_alternatives (alternative_id, activity_id, location_id, reason, created_at) FROM stdin;
9f57fbaa-a4c9-4faa-8df3-3a35cc5b2af4	76e96b83-71e1-44cd-9ba5-10e3c8b331e6	155d8562-5df0-469a-8985-9da4ef8dba86	Альтернатива в том же регионе	2026-12-15 18:01:49.740278+07
4f689a76-f564-4ef4-b478-496c1d2f4023	e5c6e48d-713c-4643-86d1-02219fd8bec3	a1db0c2c-5b90-44a7-a26c-eda375fa305d	Более короткий по времени вариант	2026-12-15 18:01:49.740278+07
f7e15cad-af88-4109-a8dd-ff31a984214c	dc9bf228-3b47-43c2-aee0-0a0dbd668d89	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	Альтернативная природная локация	2026-12-15 18:01:49.740278+07
4b7b3b7f-2ba7-42cd-bc95-8b275c17bd36	5c87306a-17af-47b8-9518-a2ba1bb4d369	155d8562-5df0-469a-8985-9da4ef8dba86	Альтернатива в том же регионе	2026-12-15 18:01:49.740278+07
\.


--
-- TOC entry 5160 (class 0 OID 17725)
-- Dependencies: 240
-- Data for Name: ai_module_requests; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.ai_module_requests (request_id, trip_id, user_id, request_type, request_body, response_body, status, created_at) FROM stdin;
\.


--
-- TOC entry 5143 (class 0 OID 17335)
-- Dependencies: 223
-- Data for Name: cities; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.cities (city_id, region_id, name, latitude, longitude) FROM stdin;
681f7992-79cd-4c2e-9e47-2ff12cadf031	ff1ba7e9-38a0-4f8e-b380-85b408966b01	Майма	51.997500	85.899700
4365f7b4-9fa6-4b0d-befb-e6a91f74cbd7	ff1ba7e9-38a0-4f8e-b380-85b408966b01	Чемал	51.406400	86.006900
0fe09717-9ada-43a4-98b3-cc4876be8ab6	ff1ba7e9-38a0-4f8e-b380-85b408966b01	Акташ	50.316700	87.616700
f7e6a4bd-0112-46fd-982b-53bcd7507f95	3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	Петрозаводск	61.784900	34.346900
71a50826-8ae8-45cd-8a71-c757a4a59942	3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	Сортавала	61.703700	30.690800
8238950e-d6c3-4423-9ab5-60793aa0e6fa	1bb00fdb-2964-432e-bcd6-8b94f581e1bc	Дербент	42.067800	48.289900
\.


--
-- TOC entry 5156 (class 0 OID 17613)
-- Dependencies: 236
-- Data for Name: day_activities; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.day_activities (activity_id, day_id, location_id, custom_title, address, start_time, end_time, visit_time_minutes, order_index, cost, notes, is_replaced) FROM stdin;
76e96b83-71e1-44cd-9ba5-10e3c8b331e6	121d48be-35db-4b53-9290-42ec3d6342a4	a1db0c2c-5b90-44a7-a26c-eda375fa305d	Смотровая площадка Чёртов палец	Республика Алтай, Майминский район, село Соузга, Чёртов палец	10:00	12:00	120	1	0.00	Остановка на смотровой	f
e5c6e48d-713c-4643-86d1-02219fd8bec3	121d48be-35db-4b53-9290-42ec3d6342a4	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	Камышлинский водопад	Республика Алтай, Шебалинский район, правый берег Катуни	13:00	17:00	240	2	500.00	Прогулка к водопаду	f
dc9bf228-3b47-43c2-aee0-0a0dbd668d89	73233572-8e4f-4dec-898b-66914d7acca2	155d8562-5df0-469a-8985-9da4ef8dba86	Гейзерное озеро в Акташе	Республика Алтай, Улаганский район, село Акташ	10:30	12:00	90	1	300.00	Осмотр озера	f
8cbbae55-adca-4e88-bae7-88e114309f7b	06029e65-f36b-45b6-b33e-ec860b2756c9	a1db0c2c-5b90-44a7-a26c-eda375fa305d	Смотровая площадка Чёртов палец	Республика Алтай, Майминский район, село Соузга, Чёртов палец	11:00	13:00	120	1	0.00	Финальная точка	f
5c87306a-17af-47b8-9518-a2ba1bb4d369	4dc74fa8-72b6-472d-aa06-907f9da91c97	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	Камышлинский водопад	Республика Алтай, Шебалинский район, правый берег Катуни	10:00	14:00	240	1	500.00	Основная локация дня	f
23b855e8-dfec-4679-82bf-8ebf03f903e0	f1228df2-0442-4bed-97b9-f33153539c8a	cfdabab8-d859-4679-95e8-eb40d3f10ebe	Горный парк Рускеала	Республика Карелия, Сортавальский район, посёлок Рускеала, Мраморная улица, 1	11:00	14:00	180	1	650.00	Прогулка по парку	f
f52e4f02-4202-46e6-9456-02f28ec2d99f	2c48a74b-8a27-4eae-946b-c2ff5a70b152	d17d7d28-3472-4aeb-bf47-30b2a3a8261e	Крепость Нарын-Кала	Республика Дагестан, Дербент, цитадель Нарын-Кала	10:00	12:30	150	1	400.00	Экскурсия по цитадели	f
\.


--
-- TOC entry 5158 (class 0 OID 17667)
-- Dependencies: 238
-- Data for Name: generation_params; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.generation_params (param_id, user_id, trip_id, budget, start_date, end_date, departure_city_id, transport_id, free_text, status, created_at) FROM stdin;
\.


--
-- TOC entry 5145 (class 0 OID 17360)
-- Dependencies: 225
-- Data for Name: interests; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.interests (interest_id, code, name, icon_url) FROM stdin;
a5cd8b5f-ca1a-4fce-9c06-b4fbd74874fa	sea	Море	
76e11590-3a83-4a7d-acf8-35787bf50c15	mountains	Горы	
8b154d07-23dd-4f22-b527-5089fb0a5c9e	water	Озёра и реки	
c70165a6-d94b-4c08-a954-d28585c04d34	nature	Природа и лес	
2c0a3f2d-1a95-4b18-8248-ae6cc2c44bfe	history	История	
140b62b9-1737-4d34-8169-9941ad7b3e11	food	Еда	
3ee4e46a-415d-4dd9-8266-6d82adaa87aa	activity	Активности и спорт	
1e26262c-5eee-42a3-9572-8ace644b54a4	relax	Отдых и релакс	
\.


--
-- TOC entry 5146 (class 0 OID 17374)
-- Dependencies: 226
-- Data for Name: location_categories; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.location_categories (category_id, code, name) FROM stdin;
f19ba6b8-a226-45a6-98b6-b43ee697db98	mountains	Горы
d2489b5c-99f6-4b64-9477-5f44f6603e88	water	Озёра и реки
520b9791-dc73-4407-9a5b-68521841643f	nature	Природа и лес
27905fdb-d489-4f8c-9e62-31008d2e1f56	history	История
\.


--
-- TOC entry 5149 (class 0 OID 17450)
-- Dependencies: 229
-- Data for Name: location_features; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.location_features (feature_id, location_id, name, value) FROM stdin;
b499ea7a-dfad-4d80-a5fc-553b2f231659	a1db0c2c-5b90-44a7-a26c-eda375fa305d	Обувь	Удобная закрытая обувь с хорошим сцеплением
9bb62849-83dd-452f-9792-f7abee313b68	a1db0c2c-5b90-44a7-a26c-eda375fa305d	Погода	Возьмите ветровку — наверху бывает свежо
3aebb7aa-a9d0-4838-86bc-aa50973d97d1	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	Тайминг	Учитывайте время на переход и смену погоды
979deb6c-7a49-4b74-8c69-132e3ba276e8	155d8562-5df0-469a-8985-9da4ef8dba86	Совет	Лучший свет для фото — в первой половине дня
\.


--
-- TOC entry 5150 (class 0 OID 17466)
-- Dependencies: 230
-- Data for Name: location_photos; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.location_photos (photo_id, location_id, url, is_main) FROM stdin;
e5866ae8-310d-4fd2-877a-489a1e04fa7f	a1db0c2c-5b90-44a7-a26c-eda375fa305d	/locations/chernov-palec-1.jpg	t
b5196310-dd65-4e05-85c7-dc12e8ee0887	a1db0c2c-5b90-44a7-a26c-eda375fa305d	/locations/chernov-palec-2.jpg	f
c8d5a3ef-fa61-493a-8c3c-f8bc494d5a3c	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	/locations/kamyshlinsky-vodopad-1.jpg	t
1d3fe1cf-cd1b-4a6c-b012-98820c7033cd	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	/locations/kamyshlinsky-vodopad-2.jpg	f
259ded59-d146-4149-8b3f-023ebb3e024b	aa2176b3-bada-4665-ac98-ecb87d4d9b8b	/locations/kamyshlinsky-vodopad-3.png	f
c11523db-aa6a-4cf1-9d54-2de86933bbfc	155d8562-5df0-469a-8985-9da4ef8dba86	/locations/geyzernoe-ozero-1.jpg	t
eb027e4d-8177-493d-943a-53af1607b65b	155d8562-5df0-469a-8985-9da4ef8dba86	/locations/geyzernoe-ozero-2.jpg	f
8adca98c-bd0b-4aed-8b63-011693bbf1fd	155d8562-5df0-469a-8985-9da4ef8dba86	/locations/geyzernoe-ozero-3.jpg	f
a4f8a353-6fdd-461c-b315-e82f565bb6d5	155d8562-5df0-469a-8985-9da4ef8dba86	/locations/geyzernoe-ozero-4.jpg	f

\.


--
-- TOC entry 5147 (class 0 OID 17385)
-- Dependencies: 227
-- Data for Name: locations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.locations (location_id, category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost, is_active, created_at) FROM stdin;
a1db0c2c-5b90-44a7-a26c-eda375fa305d	f19ba6b8-a226-45a6-98b6-b43ee697db98	ff1ba7e9-38a0-4f8e-b380-85b408966b01	681f7992-79cd-4c2e-9e47-2ff12cadf031	Смотровая площадка Чёртов палец	Скала Чёртов палец — живописный скальный выступ над долиной Катуни рядом с селом Соузга. С площадки открывается панорамный вид на реку, горы и Чемальский тракт; сюда удобно приехать утром или на закате, когда меньше туристов.	Майма	Горный Алтай	Республика Алтай, Майминский район, село Соузга, скала Чёртов палец	120	4.80	0.00	t	2026-12-15 18:01:49.740278+07
aa2176b3-bada-4665-ac98-ecb87d4d9b8b	d2489b5c-99f6-4b64-9477-5f44f6603e88	ff1ba7e9-38a0-4f8e-b380-85b408966b01	4365f7b4-9fa6-4b0d-befb-e6a91f74cbd7	Камышлинский водопад	Камышлинский водопад — каскад на горной реке Камышла в Чемальском районе. К водопаду ведёт прогулочная тропа через лес, а рядом можно отдохнуть у воды и сделать красивые кадры.	Чемал	Горный Алтай	Республика Алтай, Чемальский район, река Камышла, Камышлинский водопад	240	4.70	500.00	t	2026-12-15 18:01:49.740278+07
155d8562-5df0-469a-8985-9da4ef8dba86	d2489b5c-99f6-4b64-9477-5f44f6603e88	ff1ba7e9-38a0-4f8e-b380-85b408966b01	0fe09717-9ada-43a4-98b3-cc4876be8ab6	Гейзерное озеро в Акташе	Гейзерное озеро расположено недалеко от Акташа у Чуйского тракта. Его главная особенность — бирюзовые кольца на дне из минеральных отложений; цвет и узор зависят от сезона и освещения.	Акташ	Горный Алтай	Республика Алтай, Улаганский район, село Акташ, озеро Гейзеровое	90	4.90	300.00	t	2026-12-15 18:01:49.740278+07
cfdabab8-d859-4679-95e8-eb40d3f10ebe	520b9791-dc73-4407-9a5b-68521841643f	3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	71a50826-8ae8-45cd-8a71-c757a4a59942	Горный парк Рускеала	Горный парк Рускеала — бывший мраморный карьер с затопленными штольнями и изумрудными озёрами. По парку проложены прогулочные маршруты и тропы, а вдоль каньона можно прокатиться на лодке или посмотреть на подсветку вечером.	Сортавала	Карелия	Республика Карелия, Сортавала, Рускеала, Мраморная улица, 1	180	4.85	650.00	t	2026-12-15 18:01:49.740278+07
e53dc23b-78ea-4d34-850a-27e8ab4cf7d5	27905fdb-d489-4f8c-9e62-31008d2e1f56	3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	f7e6a4bd-0112-46fd-982b-53bcd7507f95	Набережная Петрозаводска	Онежская набережная — благоустроенная прогулочная зона на берегу Онежского озера. Здесь собраны арт-объекты, скульптуры и смотровые площадки, удобные для неспешной прогулки в любое время дня.	Петрозаводск	Карелия	Республика Карелия, Петрозаводск, Онежская набережная	120	4.75	0.00	t	2026-12-15 18:01:49.740278+07
d17d7d28-3472-4aeb-bf47-30b2a3a8261e	27905fdb-d489-4f8c-9e62-31008d2e1f56	1bb00fdb-2964-432e-bcd6-8b94f581e1bc	8238950e-d6c3-4423-9ab5-60793aa0e6fa	Крепость Нарын-Кала	Крепость Нарын-Кала — древняя цитадель на холме над Дербентом, включённая в список Всемирного наследия ЮНЕСКО. С крепостных стен и башен открываются панорамные виды на город, Каспийское море и старые кварталы магалов.	Дербент	Дагестан	Республика Дагестан, Дербент, крепость Нарын-Кала	150	4.90	400.00	t	2026-12-15 18:01:49.740278+07
\.


--
-- TOC entry 5162 (class 0 OID 17778)
-- Dependencies: 242
-- Data for Name: notifications; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.notifications (notification_id, user_id, title, message, created_at) FROM stdin;
\.


--
-- TOC entry 5159 (class 0 OID 17704)
-- Dependencies: 239
-- Data for Name: param_preferences; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.param_preferences (param_id, interest_id, details) FROM stdin;
\.


--
-- TOC entry 5142 (class 0 OID 17317)
-- Dependencies: 222
-- Data for Name: regions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.regions (region_id, name, summary, tags, recommended_budget) FROM stdin;
ff1ba7e9-38a0-4f8e-b380-85b408966b01	Горный Алтай	Хребты, бирюзовые реки, смотровые площадки и маршруты по Чуйскому тракту.	{Горы,"Озёра и реки","Природа и лес"}	65000.00
3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	Карелия	Лесные озёра, мраморные каньоны, водопады и спокойный северный отдых.	{"Озёра и реки","Природа и лес",История,"Отдых и релакс"}	45000.00
1bb00fdb-2964-432e-bcd6-8b94f581e1bc	Дагестан	Горные ущелья, старинные крепости, смотровые и местная кухня.	{Горы,История,Еда}	55000.00
\.


--
-- TOC entry 5141 (class 0 OID 17296)
-- Dependencies: 221
-- Data for Name: sessions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sessions (session_id, user_id, refresh_token_hash, user_agent, ip_address, expires_at, created_at) FROM stdin;
\.


--
-- TOC entry 5144 (class 0 OID 17349)
-- Dependencies: 224
-- Data for Name: transport_types; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.transport_types (transport_id, code, name) FROM stdin;
498ac546-9cf6-40b8-a483-b79785ddbce3	car	Автомобиль
cd36fc12-c896-4855-81e0-d1ecf4d140a6	plane	Самолёт
bd4b4395-3d40-4153-b603-32f6f9df6150	train	Поезд
\.


--
-- TOC entry 5154 (class 0 OID 17573)
-- Dependencies: 234
-- Data for Name: trip_accommodations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.trip_accommodations (trip_accommodation_id, trip_id, accommodation_id, check_in, check_out) FROM stdin;
\.


--
-- TOC entry 5161 (class 0 OID 17753)
-- Dependencies: 241
-- Data for Name: trip_change_history; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.trip_change_history (history_id, trip_id, user_id, action, payload, created_at) FROM stdin;
\.


--
-- TOC entry 5155 (class 0 OID 17594)
-- Dependencies: 235
-- Data for Name: trip_days; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.trip_days (day_id, trip_id, day_number, day_date, summary) FROM stdin;
121d48be-35db-4b53-9290-42ec3d6342a4	1867a87c-edb0-4316-819d-d12d04340fab	1	2026-05-29	Прибытие и панорамы в районе Маймы
73233572-8e4f-4dec-898b-66914d7acca2	1867a87c-edb0-4316-819d-d12d04340fab	2	2026-05-30	Маршрут вдоль Катуни и Чемала
06029e65-f36b-45b6-b33e-ec860b2756c9	1867a87c-edb0-4316-819d-d12d04340fab	3	2026-05-31	Дорога в сторону Акташа и горные озёра
4dc74fa8-72b6-472d-aa06-907f9da91c97	0e18b00e-1968-4a5c-b969-483f3cbf2619	1	2026-05-29	Водопад у Катуни
f1228df2-0442-4bed-97b9-f33153539c8a	d370faac-5509-4166-a168-ed9e0f7bf229	1	2026-06-10	Прогулка в Петрозаводске и переезд в Сортавалу
2c48a74b-8a27-4eae-946b-c2ff5a70b152	ec6a2c06-bfe3-45a3-abe2-729c1e4d6d8a	1	2026-07-05	Осмотр крепости Нарын-Кала
\.


--
-- TOC entry 5153 (class 0 OID 17526)
-- Dependencies: 233
-- Data for Name: trips; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.trips (trip_id, user_id, region_id, transport_id, title, region_name, departure_city, transport_name, start_date, end_date, days_count, budget, total_cost, status, is_template, ai_payload, created_at, updated_at) FROM stdin;
1867a87c-edb0-4316-819d-d12d04340fab	\N	ff1ba7e9-38a0-4f8e-b380-85b408966b01	498ac546-9cf6-40b8-a483-b79785ddbce3	Маршрут 1: Майма → Чемал → Акташ	Горный Алтай	Славгород	Автомобиль	2026-05-29	2026-05-31	3	120000.00	800.00	template	t	{"summary": "Смотровые площадки, водопад и переезд по Чуйскому тракту.", "cities_sequence": ["Майма", "Чемал", "Акташ"]}	2026-12-15 18:01:49.740278+07	2026-12-15 18:01:49.740278+07
0e18b00e-1968-4a5c-b969-483f3cbf2619	\N	ff1ba7e9-38a0-4f8e-b380-85b408966b01	498ac546-9cf6-40b8-a483-b79785ddbce3	Маршрут 2: Чемал → Акташ	Горный Алтай	Славгород	Автомобиль	2026-05-29	2026-05-30	2	90000.00	800.00	template	t	{"summary": "Короткий маршрут с водопадом и горным озером.", "cities_sequence": ["Чемал", "Акташ"]}	2026-12-15 18:01:49.740278+07	2026-12-15 18:01:49.740278+07
d370faac-5509-4166-a168-ed9e0f7bf229	\N	3489d6db-2a0b-49dd-9d2c-99ea87c87ab4	bd4b4395-3d40-4153-b603-32f6f9df6150	Маршрут 1: Петрозаводск → Сортавала	Карелия	Санкт-Петербург	Поезд	2026-06-10	2026-06-11	2	70000.00	650.00	template	t	{"summary": "Набережная и мраморный каньон Рускеала.", "cities_sequence": ["Петрозаводск", "Сортавала"]}	2026-12-15 18:01:49.740278+07	2026-12-15 18:01:49.740278+07
ec6a2c06-bfe3-45a3-abe2-729c1e4d6d8a	\N	1bb00fdb-2964-432e-bcd6-8b94f581e1bc	cd36fc12-c896-4855-81e0-d1ecf4d140a6	Маршрут 1: Дербент	Дагестан	Москва	Самолёт	2026-07-05	2026-07-06	2	80000.00	400.00	template	t	{"summary": "Историческая крепость и виды на побережье.", "cities_sequence": ["Дербент"]}	2026-12-15 18:01:49.740278+07	2026-12-15 18:01:49.740278+07
\.


--
-- TOC entry 5140 (class 0 OID 17272)
-- Dependencies: 220
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users (user_id, email, password_hash, full_name, departure_city, avatar_url, role, is_active, created_at, updated_at) FROM stdin;
\.


--
-- TOC entry 5151 (class 0 OID 17484)
-- Dependencies: 231
-- Data for Name: weather_slices; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.weather_slices (weather_id, location_id, forecast_date, temperature, condition, is_accessible, source) FROM stdin;
\.


--
-- TOC entry 4941 (class 2606 OID 17520)
-- Name: accommodation_options accommodation_options_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.accommodation_options
    ADD CONSTRAINT accommodation_options_pkey PRIMARY KEY (accommodation_id);


--
-- TOC entry 4951 (class 2606 OID 17656)
-- Name: activity_alternatives activity_alternatives_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.activity_alternatives
    ADD CONSTRAINT activity_alternatives_pkey PRIMARY KEY (alternative_id);


--
-- TOC entry 4957 (class 2606 OID 17742)
-- Name: ai_module_requests ai_module_requests_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ai_module_requests
    ADD CONSTRAINT ai_module_requests_pkey PRIMARY KEY (request_id);


--
-- TOC entry 4917 (class 2606 OID 17343)
-- Name: cities cities_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cities
    ADD CONSTRAINT cities_pkey PRIMARY KEY (city_id);


--
-- TOC entry 4949 (class 2606 OID 17634)
-- Name: day_activities day_activities_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.day_activities
    ADD CONSTRAINT day_activities_pkey PRIMARY KEY (activity_id);


--
-- TOC entry 4953 (class 2606 OID 17683)
-- Name: generation_params generation_params_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.generation_params
    ADD CONSTRAINT generation_params_pkey PRIMARY KEY (param_id);


--
-- TOC entry 4923 (class 2606 OID 17373)
-- Name: interests interests_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.interests
    ADD CONSTRAINT interests_code_key UNIQUE (code);


--
-- TOC entry 4925 (class 2606 OID 17371)
-- Name: interests interests_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.interests
    ADD CONSTRAINT interests_pkey PRIMARY KEY (interest_id);


--
-- TOC entry 4927 (class 2606 OID 17384)
-- Name: location_categories location_categories_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_categories
    ADD CONSTRAINT location_categories_code_key UNIQUE (code);


--
-- TOC entry 4929 (class 2606 OID 17382)
-- Name: location_categories location_categories_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_categories
    ADD CONSTRAINT location_categories_pkey PRIMARY KEY (category_id);


--
-- TOC entry 4935 (class 2606 OID 17460)
-- Name: location_features location_features_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_features
    ADD CONSTRAINT location_features_pkey PRIMARY KEY (feature_id);


--
-- TOC entry 4937 (class 2606 OID 17478)
-- Name: location_photos location_photos_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_photos
    ADD CONSTRAINT location_photos_pkey PRIMARY KEY (photo_id);


--
-- TOC entry 4933 (class 2606 OID 17444)
-- Name: location_reviews location_reviews_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_reviews
    ADD CONSTRAINT location_reviews_pkey PRIMARY KEY (review_id);


--
-- TOC entry 4931 (class 2606 OID 17411)
-- Name: locations locations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_pkey PRIMARY KEY (location_id);


--
-- TOC entry 4961 (class 2606 OID 17791)
-- Name: notifications notifications_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_pkey PRIMARY KEY (notification_id);


--
-- TOC entry 4955 (class 2606 OID 17714)
-- Name: param_preferences param_preferences_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.param_preferences
    ADD CONSTRAINT param_preferences_pkey PRIMARY KEY (param_id, interest_id);


--
-- TOC entry 4913 (class 2606 OID 17334)
-- Name: regions regions_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.regions
    ADD CONSTRAINT regions_name_key UNIQUE (name);


--
-- TOC entry 4915 (class 2606 OID 17332)
-- Name: regions regions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.regions
    ADD CONSTRAINT regions_pkey PRIMARY KEY (region_id);


--
-- TOC entry 4911 (class 2606 OID 17311)
-- Name: sessions sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sessions
    ADD CONSTRAINT sessions_pkey PRIMARY KEY (session_id);


--
-- TOC entry 4919 (class 2606 OID 17359)
-- Name: transport_types transport_types_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transport_types
    ADD CONSTRAINT transport_types_code_key UNIQUE (code);


--
-- TOC entry 4921 (class 2606 OID 17357)
-- Name: transport_types transport_types_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.transport_types
    ADD CONSTRAINT transport_types_pkey PRIMARY KEY (transport_id);


--
-- TOC entry 4945 (class 2606 OID 17583)
-- Name: trip_accommodations trip_accommodations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_accommodations
    ADD CONSTRAINT trip_accommodations_pkey PRIMARY KEY (trip_accommodation_id);


--
-- TOC entry 4959 (class 2606 OID 17767)
-- Name: trip_change_history trip_change_history_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_change_history
    ADD CONSTRAINT trip_change_history_pkey PRIMARY KEY (history_id);


--
-- TOC entry 4947 (class 2606 OID 17607)
-- Name: trip_days trip_days_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_days
    ADD CONSTRAINT trip_days_pkey PRIMARY KEY (day_id);


--
-- TOC entry 4943 (class 2606 OID 17557)
-- Name: trips trips_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trips
    ADD CONSTRAINT trips_pkey PRIMARY KEY (trip_id);


--
-- TOC entry 4907 (class 2606 OID 17295)
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- TOC entry 4909 (class 2606 OID 17293)
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- TOC entry 4939 (class 2606 OID 17496)
-- Name: weather_slices weather_slices_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather_slices
    ADD CONSTRAINT weather_slices_pkey PRIMARY KEY (weather_id);


--
-- TOC entry 4971 (class 2606 OID 17521)
-- Name: accommodation_options accommodation_options_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.accommodation_options
    ADD CONSTRAINT accommodation_options_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE SET NULL;


--
-- TOC entry 4980 (class 2606 OID 17657)
-- Name: activity_alternatives activity_alternatives_activity_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.activity_alternatives
    ADD CONSTRAINT activity_alternatives_activity_id_fkey FOREIGN KEY (activity_id) REFERENCES public.day_activities(activity_id) ON DELETE CASCADE;


--
-- TOC entry 4981 (class 2606 OID 17662)
-- Name: activity_alternatives activity_alternatives_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.activity_alternatives
    ADD CONSTRAINT activity_alternatives_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE CASCADE;


--
-- TOC entry 4988 (class 2606 OID 17743)
-- Name: ai_module_requests ai_module_requests_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ai_module_requests
    ADD CONSTRAINT ai_module_requests_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(trip_id) ON DELETE SET NULL;


--
-- TOC entry 4989 (class 2606 OID 17748)
-- Name: ai_module_requests ai_module_requests_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.ai_module_requests
    ADD CONSTRAINT ai_module_requests_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE SET NULL;


--
-- TOC entry 4963 (class 2606 OID 17344)
-- Name: cities cities_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.cities
    ADD CONSTRAINT cities_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(region_id) ON DELETE CASCADE;


--
-- TOC entry 4978 (class 2606 OID 17635)
-- Name: day_activities day_activities_day_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.day_activities
    ADD CONSTRAINT day_activities_day_id_fkey FOREIGN KEY (day_id) REFERENCES public.trip_days(day_id) ON DELETE CASCADE;


--
-- TOC entry 4979 (class 2606 OID 17640)
-- Name: day_activities day_activities_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.day_activities
    ADD CONSTRAINT day_activities_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE SET NULL;


--
-- TOC entry 4982 (class 2606 OID 17694)
-- Name: generation_params generation_params_departure_city_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.generation_params
    ADD CONSTRAINT generation_params_departure_city_id_fkey FOREIGN KEY (departure_city_id) REFERENCES public.cities(city_id) ON DELETE SET NULL;


--
-- TOC entry 4983 (class 2606 OID 17699)
-- Name: generation_params generation_params_transport_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.generation_params
    ADD CONSTRAINT generation_params_transport_id_fkey FOREIGN KEY (transport_id) REFERENCES public.transport_types(transport_id) ON DELETE SET NULL;


--
-- TOC entry 4984 (class 2606 OID 17689)
-- Name: generation_params generation_params_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.generation_params
    ADD CONSTRAINT generation_params_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(trip_id) ON DELETE SET NULL;


--
-- TOC entry 4985 (class 2606 OID 17684)
-- Name: generation_params generation_params_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.generation_params
    ADD CONSTRAINT generation_params_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE SET NULL;


--
-- TOC entry 4968 (class 2606 OID 17461)
-- Name: location_features location_features_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_features
    ADD CONSTRAINT location_features_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE CASCADE;


--
-- TOC entry 4969 (class 2606 OID 17479)
-- Name: location_photos location_photos_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_photos
    ADD CONSTRAINT location_photos_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE CASCADE;


--
-- TOC entry 4967 (class 2606 OID 17445)
-- Name: location_reviews location_reviews_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.location_reviews
    ADD CONSTRAINT location_reviews_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE CASCADE;


--
-- TOC entry 4964 (class 2606 OID 17412)
-- Name: locations locations_category_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_category_id_fkey FOREIGN KEY (category_id) REFERENCES public.location_categories(category_id) ON DELETE SET NULL;


--
-- TOC entry 4965 (class 2606 OID 17422)
-- Name: locations locations_city_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_city_id_fkey FOREIGN KEY (city_id) REFERENCES public.cities(city_id) ON DELETE SET NULL;


--
-- TOC entry 4966 (class 2606 OID 17417)
-- Name: locations locations_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.locations
    ADD CONSTRAINT locations_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(region_id) ON DELETE SET NULL;


--
-- TOC entry 4992 (class 2606 OID 17792)
-- Name: notifications notifications_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.notifications
    ADD CONSTRAINT notifications_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- TOC entry 4986 (class 2606 OID 17720)
-- Name: param_preferences param_preferences_interest_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.param_preferences
    ADD CONSTRAINT param_preferences_interest_id_fkey FOREIGN KEY (interest_id) REFERENCES public.interests(interest_id) ON DELETE CASCADE;


--
-- TOC entry 4987 (class 2606 OID 17715)
-- Name: param_preferences param_preferences_param_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.param_preferences
    ADD CONSTRAINT param_preferences_param_id_fkey FOREIGN KEY (param_id) REFERENCES public.generation_params(param_id) ON DELETE CASCADE;


--
-- TOC entry 4962 (class 2606 OID 17312)
-- Name: sessions sessions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sessions
    ADD CONSTRAINT sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- TOC entry 4975 (class 2606 OID 17589)
-- Name: trip_accommodations trip_accommodations_accommodation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_accommodations
    ADD CONSTRAINT trip_accommodations_accommodation_id_fkey FOREIGN KEY (accommodation_id) REFERENCES public.accommodation_options(accommodation_id) ON DELETE CASCADE;


--
-- TOC entry 4976 (class 2606 OID 17584)
-- Name: trip_accommodations trip_accommodations_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_accommodations
    ADD CONSTRAINT trip_accommodations_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(trip_id) ON DELETE CASCADE;


--
-- TOC entry 4990 (class 2606 OID 17768)
-- Name: trip_change_history trip_change_history_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_change_history
    ADD CONSTRAINT trip_change_history_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(trip_id) ON DELETE CASCADE;


--
-- TOC entry 4991 (class 2606 OID 17773)
-- Name: trip_change_history trip_change_history_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_change_history
    ADD CONSTRAINT trip_change_history_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE SET NULL;


--
-- TOC entry 4977 (class 2606 OID 17608)
-- Name: trip_days trip_days_trip_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trip_days
    ADD CONSTRAINT trip_days_trip_id_fkey FOREIGN KEY (trip_id) REFERENCES public.trips(trip_id) ON DELETE CASCADE;


--
-- TOC entry 4972 (class 2606 OID 17563)
-- Name: trips trips_region_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trips
    ADD CONSTRAINT trips_region_id_fkey FOREIGN KEY (region_id) REFERENCES public.regions(region_id) ON DELETE SET NULL;


--
-- TOC entry 4973 (class 2606 OID 17568)
-- Name: trips trips_transport_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trips
    ADD CONSTRAINT trips_transport_id_fkey FOREIGN KEY (transport_id) REFERENCES public.transport_types(transport_id) ON DELETE SET NULL;


--
-- TOC entry 4974 (class 2606 OID 17558)
-- Name: trips trips_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.trips
    ADD CONSTRAINT trips_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE SET NULL;


--
-- TOC entry 4970 (class 2606 OID 17497)
-- Name: weather_slices weather_slices_location_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.weather_slices
    ADD CONSTRAINT weather_slices_location_id_fkey FOREIGN KEY (location_id) REFERENCES public.locations(location_id) ON DELETE CASCADE;


-- Completed on 2026-12-15 18:08:02

--
-- PostgreSQL database dump complete
--

\unrestrict XYwefUye25THm8F3Fd5iXspWAtS963OO6vGsRV3yTPWorcp8qkCeLqFJlhif9bj

