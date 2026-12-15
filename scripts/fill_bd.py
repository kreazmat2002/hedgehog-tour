import asyncio
import asyncpg

DB_DSN = "postgresql://postgres:postgres@localhost:5432/hedgehog-tour"

TAGS = [
    ("nature", "Природа и пейзажи"),
    ("history", "История и архитектура"),
    ("gastro", "Гастрономия"),
    ("active", "Активный отдых и треккинг"),
    ("relax", "Спокойный отдых и термы"),
]

REGIONS = [
    {
        "name": "Краснодарский край",
        "hub_city_name": "Сочи",
        "hub_code": "AER",
        "lat": 43.5855,
        "lon": 39.7231,
        "avg_daily_cost": 5500,
        "min_days": 3,
        "features": ["sea", "mountains"],
        "best_months": [5, 6, 7, 8, 9, 10],
        "description": "Сочетание побережья Чёрного моря, субтропических парков и горных курортов Красной Поляны.",
        "tags": {"nature": 0.8, "active": 0.8, "relax": 0.9, "gastro": 0.7, "history": 0.3},
        "cities": [
            {
                "name": "Сочи",
                "station_code": "AER",
                "lat": 43.5855,
                "lon": 39.7231,
                "is_regional_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 5500,
                "description": "Приморский курорт с набережными, дендрарием и Олимпийским парком.",
                "pois": [
                    ("Парк Дендрарий", 43.5698, 39.7429, 150, 540, 1140, 320, "nature", "Коллекция субтропических растений и канатная дорога на смотровую."),
                    ("Олимпийский парк", 43.4055, 39.9548, 180, 480, 1380, 0, "history", "Стадионы, набережная Имеретинки и вечернее шоу поющих фонтанов."),
                    ("Тисо-самшитовая роща", 43.5276, 39.8732, 210, 540, 1080, 300, "active", "Реликтовый лес с пешими тропами вдоль каньона реки Хоста."),
                ],
            },
            {
                "name": "Красная Поляна",
                "station_code": None,
                "lat": 43.6792,
                "lon": 40.2055,
                "is_regional_hub": False,
                "transfer_from_hub_min": 45,
                "transfer_from_hub_cost": 500,
                "avg_daily_cost": 6500,
                "description": "Горный кластер с канатными дорогами, водопадами и панорамами Кавказского хребта.",
                "pois": [
                    ("Роза Пик (2320 м)", 43.6261, 40.3056, 240, 540, 1020, 2450, "nature", "Подъём по канатной дороге на главную смотровую площадку хребта Аибга."),
                    ("Парк водопадов Менделиха", 43.6114, 40.3122, 180, 570, 990, 0, "active", "Пеший маршрут по южному склону к семи горным водопадам."),
                ],
            },
        ],
    },
    {
        "name": "Калининградская область",
        "hub_city_name": "Калининград",
        "hub_code": "KGD",
        "lat": 54.7104,
        "lon": 20.4522,
        "avg_daily_cost": 4500,
        "min_days": 3,
        "features": ["sea"],
        "best_months": [4, 5, 6, 7, 8, 9, 10],
        "description": "Европейская архитектура, балтийское побережье, сосновые дюны Куршской косы и янтарный промысел.",
        "tags": {"history": 0.9, "nature": 0.8, "gastro": 0.8, "relax": 0.7, "active": 0.5},
        "cities": [
            {
                "name": "Калининград",
                "station_code": "KGD",
                "lat": 54.7104,
                "lon": 20.4522,
                "is_regional_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4500,
                "description": "Исторический центр бывшего Кёнигсберга, остров Канта и Музей Мирового океана.",
                "pois": [
                    ("Остров Канта и Кафедральный собор", 54.7065, 20.5117, 120, 600, 1140, 500, "history", "Готический собор XIV века, парк скульптур и органные концерты."),
                    ("Музей Мирового океана", 54.7056, 20.5015, 180, 600, 1080, 600, "history", "Набережная исторического флота с научно-исследовательским судном «Витязь»."),
                    ("Район Амалиенау", 54.7195, 20.4648, 120, 0, 1440, 0, "relax", "Прогулка среди довоенных немецких вилл в городе-саде."),
                ],
            },
            {
                "name": "Зеленоградск",
                "station_code": None,
                "lat": 54.9589,
                "lon": 20.4765,
                "is_regional_hub": False,
                "transfer_from_hub_min": 35,
                "transfer_from_hub_cost": 200,
                "avg_daily_cost": 4800,
                "description": "Уютный курортный городок на берегу Балтики и ворота на Куршскую косу.",
                "pois": [
                    ("Курортный проспект и променад", 54.9612, 20.4774, 150, 0, 1440, 0, "relax", "Пешеходная улица с исторической застройкой и выход к песчаному пляжу."),
                    ("Нацпарк «Куршская коса» (Высота Эфа)", 55.1642, 20.7611, 240, 540, 1140, 400, "nature", "Подвижные песчаные дюны между Балтийским морем и Куршским заливом."),
                ],
            },
        ],
    },
    {
        "name": "Республика Алтай",
        "hub_city_name": "Горно-Алтайск",
        "hub_code": "RGK",
        "lat": 51.9581,
        "lon": 85.9603,
        "avg_daily_cost": 4800,
        "min_days": 4,
        "features": ["mountains"],
        "best_months": [5, 6, 7, 8, 9],
        "description": "Бирюзовая Катунь, перевалы Чуйского тракта, горные озёра и уединённые эко-отели.",
        "tags": {"nature": 1.0, "active": 0.9, "relax": 0.7, "history": 0.4, "gastro": 0.5},
        "cities": [
            {
                "name": "Горно-Алтайск",
                "station_code": "RGK",
                "lat": 51.9581,
                "lon": 85.9603,
                "is_regional_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4200,
                "description": "Столица региона и стартовая точка путешествий по Чуйскому тракту.",
                "pois": [
                    ("Национальный музей им. А. В. Анохина", 51.9567, 85.9612, 120, 600, 1080, 350, "history", "Экспозиция по истории Алтая и зал «Принцессы Укока»."),
                    ("Гора Тугая (смотровая)", 51.9465, 85.9511, 90, 0, 1440, 0, "nature", "Панорамный вид на город в окружении горных хребтов."),
                ],
            },
            {
                "name": "Чемал",
                "station_code": None,
                "lat": 51.4116,
                "lon": 86.0049,
                "is_regional_hub": False,
                "transfer_from_hub_min": 90,
                "transfer_from_hub_cost": 800,
                "avg_daily_cost": 5000,
                "description": "Курортное село в долине Катуни с мягким микроклиматом и скальными тропами.",
                "pois": [
                    ("Остров Патмос и Козья тропа", 51.3988, 86.0014, 150, 540, 1140, 0, "nature", "Подвесной мост над Катунью и живописная тропа вдоль обрыва к ГЭС."),
                    ("Ороктойский мост и пороги", 51.1194, 86.1652, 180, 0, 1440, 0, "active", "Самое глубокое и узкое место Катуни в окружении чёрных скал."),
                ],
            },
        ],
    },
    {
        "name": "Республика Карелия",
        "hub_city_name": "Петрозаводск",
        "hub_code": "PES",
        "lat": 61.7849,
        "lon": 34.3469,
        "avg_daily_cost": 4200,
        "min_days": 2,
        "features": ["lake", "nature"],
        "best_months": [1, 2, 3, 5, 6, 7, 8, 9, 12],
        "description": "Ладожские шхеры, Онежское озеро, мраморные каньоны и деревянное зодчество севера.",
        "tags": {"nature": 1.0, "active": 0.7, "history": 0.7, "relax": 0.8, "gastro": 0.6},
        "cities": [
            {
                "name": "Петрозаводск",
                "station_code": "PES",
                "lat": 61.7849,
                "lon": 34.3469,
                "is_regional_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4000,
                "description": "Набережная Онежского озера и отправление метеоров на остров Кижи.",
                "pois": [
                    ("Онежская набережная", 61.7918, 34.3842, 90, 0, 1440, 0, "relax", "Прогулочная зона вдоль озера с музеем авангардных скульптур под открытым небом."),
                    ("Водопад Кивач", 62.2681, 33.9803, 180, 540, 1140, 320, "nature", "Равнинный водопад в старейшем заповеднике с дендрарием карельской берёзы."),
                ],
            },
            {
                "name": "Сортавала",
                "station_code": None,
                "lat": 61.7027,
                "lon": 30.6912,
                "is_regional_hub": False,
                "transfer_from_hub_min": 210,
                "transfer_from_hub_cost": 1200,
                "avg_daily_cost": 4600,
                "description": "Город с финской архитектурой на берегу Ладоги рядом с парком Рускеала.",
                "pois": [
                    ("Горный парк Рускеала", 61.9482, 30.5819, 240, 540, 1140, 600, "nature", "Мраморный каньон с бирюзовой водой, гротами и ретропоездом."),
                    ("Ладожские шхеры (водная прогулка)", 61.6985, 30.7011, 180, 600, 1080, 2000, "active", "Катерная экскурсия по скалистым островам северной Ладоги."),
                ],
            },
        ],
    },
    {
        "name": "Ставропольский край (КМВ)",
        "hub_city_name": "Минеральные Воды",
        "hub_code": "MRV",
        "lat": 44.2103,
        "lon": 43.1353,
        "avg_daily_cost": 4000,
        "min_days": 3,
        "features": ["mountains"],
        "best_months": [3, 4, 5, 6, 7, 8, 9, 10, 11],
        "description": "Курортные парки, нарзанные галереи, горы-лакколиты и виды на двуглавый Эльбрус.",
        "tags": {"relax": 0.9, "nature": 0.8, "history": 0.8, "active": 0.6, "gastro": 0.7},
        "cities": [
            {
                "name": "Кисловодск",
                "station_code": None,
                "lat": 43.9052,
                "lon": 42.7168,
                "is_regional_hub": False,
                "transfer_from_hub_min": 50,
                "transfer_from_hub_cost": 400,
                "avg_daily_cost": 4200,
                "description": "Самый солнечный город КМВ с крупнейшим в Европе рукотворным парком.",
                "pois": [
                    ("Кисловодский национальный парк и Долина роз", 43.8965, 42.7312, 210, 0, 1440, 0, "nature", "Терренкуры среди сосен, канатная дорога и панорама Эльбруса в ясную погоду."),
                    ("Нарзанная галерея и Курортный бульвар", 43.8998, 42.7176, 90, 420, 1140, 0, "relax", "Дегустация трёх видов минеральной воды в неоготическом здании XIX века."),
                ],
            },
            {
                "name": "Пятигорск",
                "station_code": None,
                "lat": 44.0486,
                "lon": 43.0594,
                "is_regional_hub": False,
                "transfer_from_hub_min": 30,
                "transfer_from_hub_cost": 250,
                "avg_daily_cost": 3900,
                "description": "Город у подножия горы Машук с лермонтовскими местами и бесстыжими ваннами.",
                "pois": [
                    ("Гора Машук и озеро Провал", 44.0458, 43.0954, 180, 540, 1200, 400, "nature", "Подъём на вершину Машука и прогулка к подземному сероводородному озеру."),
                    ("Парк «Цветник» и грот Дианы", 44.0369, 43.0772, 120, 0, 1440, 0, "history", "Исторический курортный центр с кофейней Гукасова и Эоловой арфой."),
                ],
            },
        ],
    },
    {
        "name": "Республика Татарстан",
        "hub_city_name": "Казань",
        "hub_code": "KZN",
        "lat": 55.7961,
        "lon": 49.1064,
        "avg_daily_cost": 4300,
        "min_days": 2,
        "features": [],
        "best_months": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        "description": "Стык восточной и европейской культур, белокаменный Кремль и насыщенная татарская кухня.",
        "tags": {"history": 0.9, "gastro": 1.0, "relax": 0.6, "nature": 0.4, "active": 0.5},
        "cities": [
            {
                "name": "Казань",
                "station_code": "KZN",
                "lat": 55.7961,
                "lon": 49.1064,
                "is_regional_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4300,
                "description": "Столица Татарстана с Кремлём, Старо-Татарской слободой и набережной Кабана.",
                "pois": [
                    ("Казанский Кремль и мечеть Кул-Шариф", 55.7985, 49.1052, 150, 480, 1320, 0, "history", "Объект ЮНЕСКО с башней Сююмбике и смотровой площадкой на Казанку."),
                    ("Старо-Татарская слобода и озеро Кабан", 55.7812, 49.1178, 150, 0, 1440, 0, "gastro", "Исторические деревянные дома, набережная и рестораны национальной кухни."),
                    ("Центр семьи «Казан» (смотровая)", 55.8128, 49.1084, 60, 600, 1200, 200, "relax", "Обзорная площадка на высоте 32 метров с видом на Кремль."),
                ],
            },
            {
                "name": "Свияжск",
                "station_code": None,
                "lat": 55.7711,
                "lon": 48.6594,
                "is_regional_hub": False,
                "transfer_from_hub_min": 60,
                "transfer_from_hub_cost": 350,
                "avg_daily_cost": 3800,
                "description": "Остров-град XVI века в месте слияния рек Свияги и Волги.",
                "pois": [
                    ("Успенский монастырь и музей истории Свияжска", 55.7718, 48.6562, 180, 540, 1080, 500, "history", "Старинные храмы с фресками времён Ивана Грозного и ремесленные слободы."),
                ],
            },
        ],
    },
]

async def seed() -> None:
    conn = await asyncpg.connect(DB_DSN)
    try:
        async with conn.transaction():
            await conn.execute("TRUNCATE TABLE pois, cities, region_tags, tags, regions RESTART IDENTITY CASCADE;")

            tag_map: dict[str, int] = {}
            for slug, name in TAGS:
                tag_id = await conn.fetchval(
                    "INSERT INTO tags (slug, name) VALUES ($1, $2) RETURNING id;",
                    slug, name
                )
                tag_map[slug] = tag_id

            for reg in REGIONS:
                region_id = await conn.fetchval(
                    """
                    INSERT INTO regions (
                        name, hub_city_name, hub_code, lat, lon,
                        avg_daily_cost, min_days, features, best_months, description
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    RETURNING id;
                    """,
                    reg["name"], reg["hub_city_name"], reg["hub_code"],
                    reg["lat"], reg["lon"], reg["avg_daily_cost"],
                    reg["min_days"], reg["features"], reg["best_months"], reg["description"]
                )

                for slug, weight in reg["tags"].items():
                    await conn.execute(
                        "INSERT INTO region_tags (region_id, tag_id, weight) VALUES ($1, $2, $3);",
                        region_id, tag_map[slug], weight
                    )

                for city in reg["cities"]:
                    city_id = await conn.fetchval(
                        """
                        INSERT INTO cities (
                            region_id, name, station_code, lat, lon,
                            is_regional_hub, transfer_from_hub_min, transfer_from_hub_cost,
                            avg_daily_cost, description
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                        RETURNING id;
                        """,
                        region_id, city["name"], city["station_code"],
                        city["lat"], city["lon"], city["is_regional_hub"],
                        city["transfer_from_hub_min"], city["transfer_from_hub_cost"],
                        city["avg_daily_cost"], city["description"]
                    )

                    for poi in city["pois"]:
                        await conn.execute(
                            """
                            INSERT INTO pois (
                                city_id, name, lat, lon, duration_min,
                                open_min, close_min, cost, tag_slug, description
                            )
                            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10);
                            """,
                            city_id, *poi
                        )
        print("База данных успешно заполнена тестовыми данными.")
    finally:
        await conn.close()

if __name__ == "__main__":
    asyncio.run(seed())