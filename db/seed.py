import asyncio
import os
import asyncpg

DB_DSN = os.getenv("DB_DSN", "postgresql://postgres:postgres@localhost:5432/hedgehog-tour")

TAGS = [
    ("nature", "Природа и пейзажи"),
    ("history", "История и архитектура"),
    ("gastro", "Гастрономия и локальная кухня"),
    ("active", "Активный отдых и треккинг"),
    ("relax", "Спокойный отдых и оздоровление"),
]

DESTINATIONS = [
    {
        "name": "Алтай",
        "included_subjects": ["Республика Алтай", "Алтайский край"],
        "hub_city_name": "Горно-Алтайск",
        "hub_code": "RGK",
        "lat": 51.9581,
        "lon": 85.9603,
        "avg_daily_cost": 4700,
        "min_days": 3,
        "features": ["mountains"],
        "best_months": [1, 2, 5, 6, 7, 8, 9, 10, 12],
        "description": "Объединённый маршрут по Республике Алтай и Алтайскому краю: горная Катунь, перевалы и термальные курорты Белокурихи.",
        "tags": {"nature": 1.0, "active": 0.9, "relax": 0.8, "history": 0.4, "gastro": 0.6},
        "cities": [
            {
                "federal_subject": "Республика Алтай",
                "name": "Горно-Алтайск",
                "station_code": "RGK",
                "lat": 51.9581,
                "lon": 85.9603,
                "is_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4200,
                "description": "Ворота Горного Алтая и начало Чуйского тракта.",
                "pois": [
                    ("Национальный музей им. А. В. Анохина", 51.9567, 85.9612, 120, 600, 1080, 350, "history", 4.8, "Экспозиция по культуре кочевников и зал Принцессы Укока."),
                    ("Гора Тугая", 51.9465, 85.9511, 90, 0, 1440, 0, "nature", 4.6, "Смотровая площадка с панорамой города и горных хребтов."),
                ],
            },
            {
                "federal_subject": "Республика Алтай",
                "name": "Чемал",
                "station_code": None,
                "lat": 51.4116,
                "lon": 86.0049,
                "is_hub": False,
                "transfer_from_hub_min": 90,
                "transfer_from_hub_cost": 800,
                "avg_daily_cost": 5000,
                "description": "Курортное село в долине Катуни со скальными тропами и подвесными мостами.",
                "pois": [
                    ("Остров Патмос и Козья тропа", 51.3988, 86.0014, 150, 540, 1140, 0, "nature", 4.9, "Подвесной мост над бирюзовой Катунью и тропа вдоль обрыва."),
                    ("Ороктойский мост и пороги Тельдекпень", 51.1194, 86.1652, 180, 0, 1440, 0, "active", 4.8, "Самый глубокий участок Катуни среди вулканических скал."),
                ],
            },
            {
                "federal_subject": "Алтайский край",
                "name": "Белокуриха",
                "station_code": None,
                "lat": 51.9956,
                "lon": 84.9852,
                "is_hub": False,
                "transfer_from_hub_min": 110,
                "transfer_from_hub_cost": 900,
                "avg_daily_cost": 4900,
                "description": "Бальнеологический курорт в предгорьях Алтая с радоновыми источниками и терренкурами.",
                "pois": [
                    ("Гора Церковка и канатная дорога", 51.9682, 84.9715, 180, 540, 1080, 900, "nature", 4.8, "Подъём на вершину с гранитными останцами и видом на Бийскую равнину."),
                    ("Термальный комплекс и терренкур Старая мельница", 51.9814, 84.9821, 150, 540, 1260, 1500, "relax", 4.7, "Прогулка вдоль горной реки Белокурихи и отдых в термальных бассейнах."),
                ],
            },
        ],
    },
    {
        "name": "Байкал",
        "included_subjects": ["Иркутская область", "Республика Бурятия"],
        "hub_city_name": "Иркутск",
        "hub_code": "IKT",
        "lat": 52.2869,
        "lon": 104.3050,
        "avg_daily_cost": 4900,
        "min_days": 4,
        "features": ["lake", "mountains"],
        "best_months": [2, 3, 6, 7, 8, 9],
        "description": "Западный и восточный берега Байкала: исторический Иркутск, Листвянка, остров Ольхон и бурятский колорит.",
        "tags": {"nature": 1.0, "active": 0.8, "history": 0.7, "gastro": 0.7, "relax": 0.6},
        "cities": [
            {
                "federal_subject": "Иркутская область",
                "name": "Иркутск",
                "station_code": "IKT",
                "lat": 52.2869,
                "lon": 104.3050,
                "is_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4300,
                "description": "Исторический центр Восточной Сибири с деревянным зодчеством и 130-м кварталом.",
                "pois": [
                    ("130-й квартал и Иркутская слобода", 52.2736, 104.2908, 120, 0, 1440, 0, "gastro", 4.7, "Воссозданная историческая застройка с ресторанами сибирской кухни."),
                    ("Набережная Ангары и Московские ворота", 52.2932, 104.2814, 90, 0, 1440, 0, "history", 4.6, "Прогулка вдоль единственной реки, вытекающей из Байкала."),
                ],
            },
            {
                "federal_subject": "Иркутская область",
                "name": "Листвянка",
                "station_code": None,
                "lat": 51.8528,
                "lon": 104.8692,
                "is_hub": False,
                "transfer_from_hub_min": 60,
                "transfer_from_hub_cost": 350,
                "avg_daily_cost": 5200,
                "description": "Ближайший к Иркутску посёлок на берегу Байкала у истока Ангары.",
                "pois": [
                    ("Байкальский музей СО РАН", 51.8681, 104.8322, 120, 540, 1140, 500, "nature", 4.8, "Аквариумы с байкальскими нерпами и виртуальное погружение на дно озера."),
                    ("Камень Черского (смотровая)", 51.8725, 104.8415, 120, 540, 1080, 450, "nature", 4.9, "Панорама истока Ангары, Шаман-камня и хребта Хамар-Дабан."),
                ],
            },
            {
                "federal_subject": "Республика Бурятия",
                "name": "Улан-Удэ",
                "station_code": "UUD",
                "lat": 51.8348,
                "lon": 107.5845,
                "is_hub": True,
                "transfer_from_hub_min": 360,
                "transfer_from_hub_cost": 1800,
                "avg_daily_cost": 4100,
                "description": "Столица Бурятии, центр российского буддизма и гастрономии бууз.",
                "pois": [
                    ("Иволгинский дацан", 51.7418, 107.2031, 180, 540, 1080, 300, "history", 4.9, "Крупнейший буддийский монастырский комплекс России в 30 км от города."),
                    ("Этнографический музей народов Забайкалья", 51.8894, 107.6512, 150, 540, 1020, 350, "history", 4.7, "Музей под открытым небом с юртами, старообрядческими усадьбами и живым уголком."),
                ],
            },
        ],
    },
    {
        "name": "Кавказские Минеральные Воды",
        "included_subjects": ["Ставропольский край", "Карачаево-Черкесская Республика"],
        "hub_city_name": "Минеральные Воды",
        "hub_code": "MRV",
        "lat": 44.2103,
        "lon": 43.1353,
        "avg_daily_cost": 4300,
        "min_days": 3,
        "features": ["mountains"],
        "best_months": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
        "description": "Курортные парки Кисловодска и Пятигорска в сочетании с высокогорными ущельями Домбая.",
        "tags": {"relax": 0.9, "nature": 0.9, "history": 0.8, "active": 0.8, "gastro": 0.7},
        "cities": [
            {
                "federal_subject": "Ставропольский край",
                "name": "Кисловодск",
                "station_code": None,
                "lat": 43.9052,
                "lon": 42.7168,
                "is_hub": False,
                "transfer_from_hub_min": 50,
                "transfer_from_hub_cost": 400,
                "avg_daily_cost": 4300,
                "description": "Солнечный курорт с крупнейшим в Европе горным парком и нарзанными галереями.",
                "pois": [
                    ("Кисловодский национальный парк и Долина роз", 43.8965, 42.7312, 210, 0, 1440, 0, "nature", 4.9, "Терренкуры среди сосен и смотровые площадки с видом на Эльбрус."),
                    ("Нарзанная галерея и Курортный бульвар", 43.8998, 42.7176, 90, 420, 1140, 0, "relax", 4.7, "Дегустация минеральной воды и прогулка по историческому бульвару."),
                ],
            },
            {
                "federal_subject": "Ставропольский край",
                "name": "Пятигорск",
                "station_code": None,
                "lat": 44.0486,
                "lon": 43.0594,
                "is_hub": False,
                "transfer_from_hub_min": 30,
                "transfer_from_hub_cost": 250,
                "avg_daily_cost": 3900,
                "description": "Город у подножия горы Машук с лермонтовскими местами и панорамой Кавказского хребта.",
                "pois": [
                    ("Гора Машук и озеро Провал", 44.0458, 43.0954, 180, 540, 1200, 400, "nature", 4.8, "Канатная дорога на вершину Машука и подземное сероводородное озеро."),
                    ("Парк «Цветник» и Эолова арфа", 44.0369, 43.0772, 120, 0, 1440, 0, "history", 4.7, "Курортная архитектура XIX века и бельведер на склоне горы."),
                ],
            },
            {
                "federal_subject": "Карачаево-Черкесская Республика",
                "name": "Домбай",
                "station_code": None,
                "lat": 43.2906,
                "lon": 41.6247,
                "is_hub": False,
                "transfer_from_hub_min": 180,
                "transfer_from_hub_cost": 1500,
                "avg_daily_cost": 5200,
                "description": "Высокогорный посёлок среди пихтовых лесов, ледников и бирюзовых горных рек.",
                "pois": [
                    ("Хребет Мусса-Ачитара (3012 м)", 43.2798, 41.6624, 240, 540, 1020, 2200, "active", 4.9, "Каскад канатных дорог с обзором на вершины Домбай-Ульген и Белалакая."),
                    ("Алибекский водопад и ущелье", 43.3012, 41.5784, 210, 540, 1080, 200, "active", 4.8, "Трекинг по Тебердинскому заповеднику к леднику Алибек."),
                ],
            },
        ],
    },
    {
        "name": "Краснодарский край",
        "included_subjects": ["Краснодарский край"],
        "hub_city_name": "Сочи",
        "hub_code": "AER",
        "lat": 43.5855,
        "lon": 39.7231,
        "avg_daily_cost": 5500,
        "min_days": 3,
        "features": ["sea", "mountains"],
        "best_months": [4, 5, 6, 7, 8, 9, 10],
        "description": "Побережье Чёрного моря, субтропические парки Сочи и горные курорты Красной Поляны.",
        "tags": {"nature": 0.8, "active": 0.8, "relax": 0.9, "gastro": 0.7, "history": 0.3},
        "cities": [
            {
                "federal_subject": "Краснодарский край",
                "name": "Сочи",
                "station_code": "AER",
                "lat": 43.5855,
                "lon": 39.7231,
                "is_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 5500,
                "description": "Приморский курорт с набережными, дендрарием и Олимпийским парком.",
                "pois": [
                    ("Парк Дендрарий", 43.5698, 39.7429, 150, 540, 1140, 320, "nature", 4.7, "Коллекция субтропических растений и канатная дорога на смотровую."),
                    ("Олимпийский парк", 43.4055, 39.9548, 180, 480, 1380, 0, "history", 4.8, "Набережная Имеретинки и вечернее шоу поющих фонтанов."),
                    ("Тисо-самшитовая роща", 43.5276, 39.8732, 210, 540, 1080, 300, "active", 4.9, "Реликтовый лес с тропами вдоль каньона реки Хоста."),
                ],
            },
            {
                "federal_subject": "Краснодарский край",
                "name": "Красная Поляна",
                "station_code": None,
                "lat": 43.6792,
                "lon": 40.2055,
                "is_hub": False,
                "transfer_from_hub_min": 45,
                "transfer_from_hub_cost": 500,
                "avg_daily_cost": 6500,
                "description": "Горный кластер с канатными дорогами, водопадами и панорамами хребта Аибга.",
                "pois": [
                    ("Роза Пик (2320 м)", 43.6261, 40.3056, 240, 540, 1020, 2450, "nature", 4.9, "Подъём по канатной дороге на панорамную площадку над облаками."),
                    ("Парк водопадов Менделиха", 43.6114, 40.3122, 180, 570, 990, 0, "active", 4.8, "Пеший маршрут по южному склону к семи горным водопадам."),
                ],
            },
        ],
    },
    {
        "name": "Калининградская область",
        "included_subjects": ["Калининградская область"],
        "hub_city_name": "Калининград",
        "hub_code": "KGD",
        "lat": 54.7104,
        "lon": 20.4522,
        "avg_daily_cost": 4600,
        "min_days": 3,
        "features": ["sea"],
        "best_months": [4, 5, 6, 7, 8, 9, 10],
        "description": "Европейская архитектура, балтийское побережье, сосновые дюны Куршской косы и гастрономия.",
        "tags": {"history": 0.9, "nature": 0.8, "gastro": 0.9, "relax": 0.7, "active": 0.5},
        "cities": [
            {
                "federal_subject": "Калининградская область",
                "name": "Калининград",
                "station_code": "KGD",
                "lat": 54.7104,
                "lon": 20.4522,
                "is_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4500,
                "description": "Исторический центр Кёнигсберга, остров Канта и Музей Мирового океана.",
                "pois": [
                    ("Остров Канта и Кафедральный собор", 54.7065, 20.5117, 120, 600, 1140, 500, "history", 4.9, "Готический собор XIV века, парк скульптур и органные концерты."),
                    ("Музей Мирового океана", 54.7056, 20.5015, 180, 600, 1080, 600, "history", 4.8, "Набережная исторического флота с научным судном «Витязь»."),
                    ("Район Амалиенау", 54.7195, 20.4648, 120, 0, 1440, 0, "relax", 4.7, "Прогулка среди довоенных вилл в историческом районе города-сада."),
                ],
            },
            {
                "federal_subject": "Калининградская область",
                "name": "Зеленоградск",
                "station_code": None,
                "lat": 54.9589,
                "lon": 20.4765,
                "is_hub": False,
                "transfer_from_hub_min": 35,
                "transfer_from_hub_cost": 200,
                "avg_daily_cost": 4800,
                "description": "Курортный городок на берегу Балтики и ворота на Куршскую косу.",
                "pois": [
                    ("Курортный проспект и променад", 54.9612, 20.4774, 150, 0, 1440, 0, "relax", 4.8, "Пешеходная улица с исторической застройкой и песчаным пляжем."),
                    ("Нацпарк «Куршская коса» (Высота Эфа)", 55.1642, 20.7611, 240, 540, 1140, 400, "nature", 4.9, "Подвижные песчаные дюны между Балтийским морем и Куршским заливом."),
                ],
            },
        ],
    },
    {
        "name": "Карелия",
        "included_subjects": ["Республика Карелия"],
        "hub_city_name": "Петрозаводск",
        "hub_code": "PES",
        "lat": 61.7849,
        "lon": 34.3469,
        "avg_daily_cost": 4300,
        "min_days": 2,
        "features": ["lake"],
        "best_months": [1, 2, 3, 5, 6, 7, 8, 9, 12],
        "description": "Ладожские шхеры, Онежское озеро, мраморный каньон Рускеала и северная природа.",
        "tags": {"nature": 1.0, "active": 0.7, "history": 0.7, "relax": 0.8, "gastro": 0.6},
        "cities": [
            {
                "federal_subject": "Республика Карелия",
                "name": "Петрозаводск",
                "station_code": "PES",
                "lat": 61.7849,
                "lon": 34.3469,
                "is_hub": True,
                "transfer_from_hub_min": 0,
                "transfer_from_hub_cost": 0,
                "avg_daily_cost": 4000,
                "description": "Столица Карелии на берегу Онежского озера.",
                "pois": [
                    ("Онежская набережная", 61.7918, 34.3842, 90, 0, 1440, 0, "relax", 4.7, "Прогулочная набережная со скульптурами городов-побратимов."),
                    ("Водопад Кивач", 62.2681, 33.9803, 180, 540, 1140, 320, "nature", 4.8, "Равнинный водопад в заповеднике с дендрарием карельской берёзы."),
                ],
            },
            {
                "federal_subject": "Республика Карелия",
                "name": "Сортавала",
                "station_code": None,
                "lat": 61.7027,
                "lon": 30.6912,
                "is_hub": False,
                "transfer_from_hub_min": 210,
                "transfer_from_hub_cost": 1200,
                "avg_daily_cost": 4600,
                "description": "Город с северным модерном на берегу Ладоги рядом с парком Рускеала.",
                "pois": [
                    ("Горный парк Рускеала", 61.9482, 30.5819, 240, 540, 1140, 600, "nature", 4.9, "Мраморный каньон с изумрудной водой, подземными гротами и ретропоездом."),
                    ("Ладожские шхеры", 61.6985, 30.7011, 180, 600, 1080, 2000, "active", 4.9, "Водная прогулка среди скалистых островов северной Ладоги."),
                ],
            },
        ],
    },
]


async def seed() -> None:
    conn = await asyncpg.connect(DB_DSN)
    try:
        async with conn.transaction():
            await conn.execute(
                "TRUNCATE TABLE trips, pois, cities, destination_tags, tags, destinations RESTART IDENTITY CASCADE;"
            )

            tag_map: dict[str, int] = {}
            for slug, name in TAGS:
                tag_id = await conn.fetchval(
                    "INSERT INTO tags (slug, name) VALUES ($1, $2) RETURNING id;",
                    slug,
                    name,
                )
                tag_map[slug] = tag_id

            for dest in DESTINATIONS:
                dest_id = await conn.fetchval(
                    """
                    INSERT INTO destinations (
                        name, included_subjects, hub_city_name, hub_code,
                        lat, lon, avg_daily_cost, min_days, features, best_months, description
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                    RETURNING id;
                    """,
                    dest["name"],
                    dest["included_subjects"],
                    dest["hub_city_name"],
                    dest["hub_code"],
                    dest["lat"],
                    dest["lon"],
                    dest["avg_daily_cost"],
                    dest["min_days"],
                    dest["features"],
                    dest["best_months"],
                    dest["description"],
                )

                for slug, weight in dest["tags"].items():
                    await conn.execute(
                        "INSERT INTO destination_tags (destination_id, tag_id, weight) VALUES ($1, $2, $3);",
                        dest_id,
                        tag_map[slug],
                        weight,
                    )

                for city in dest["cities"]:
                    city_id = await conn.fetchval(
                        """
                        INSERT INTO cities (
                            destination_id, federal_subject, name, station_code,
                            lat, lon, is_hub, transfer_from_hub_min,
                            transfer_from_hub_cost, avg_daily_cost, description
                        )
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                        RETURNING id;
                        """,
                        dest_id,
                        city["federal_subject"],
                        city["name"],
                        city["station_code"],
                        city["lat"],
                        city["lon"],
                        city["is_hub"],
                        city["transfer_from_hub_min"],
                        city["transfer_from_hub_cost"],
                        city["avg_daily_cost"],
                        city["description"],
                    )

                    for poi in city["pois"]:
                        await conn.execute(
                            """
                            INSERT INTO pois (
                                city_id, name, lat, lon, duration_min,
                                open_min, close_min, cost, tag_slug, rating, description
                            )
                            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11);
                            """,
                            city_id,
                            *poi,
                        )
        print("База данных успешно заполнена: 6 направлений (включая объединённые макрорегионы) и точки интереса.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(seed())