import asyncio
import hashlib
import os
from datetime import date, timedelta
import asyncpg

DB_DSN = os.getenv("DB_DSN", "postgresql://postgres:postgres@localhost:5432/eg_tour")


def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()


async def main():
    conn = await asyncpg.connect(DB_DSN)
    try:
        # 1. Пользователь (персонаж Намджун из пояснительной записки)
        user_id = await conn.fetchval(
            """
            INSERT INTO users (email, password_hash, full_name, departure_city)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (email) DO UPDATE SET full_name = EXCLUDED.full_name
            RETURNING user_id
            """,
            "demo@ezhtur.ru",
            hash_pw("demo123"),
            "Намджун",
            "Славгород",
        )

        # 2. Регионы
        altai_id = await conn.fetchval(
            """
            INSERT INTO regions (name, summary, tags, recommended_budget)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (name) DO UPDATE SET summary = EXCLUDED.summary
            RETURNING region_id
            """,
            "Горный Алтай",
            "Величественные горные хребты, бирюзовая Катунь, высокогорные озёра и малолюдные локации.",
            ["Горы", "Озёра и реки", "Природа и лес", "Активности и спорт"],
            90000,
        )
        karelia_id = await conn.fetchval(
            """
            INSERT INTO regions (name, summary, tags, recommended_budget)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (name) DO UPDATE SET summary = EXCLUDED.summary
            RETURNING region_id
            """,
            "Карелия",
            "Ладожские шхеры, лесные озёра, водопады и мраморный каньон Рускеала.",
            ["Озёра и реки", "Природа и лес", "История", "Отдых и релакс"],
            55000,
        )
        dagestan_id = await conn.fetchval(
            """
            INSERT INTO regions (name, summary, tags, recommended_budget)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (name) DO UPDATE SET summary = EXCLUDED.summary
            RETURNING region_id
            """,
            "Дагестан",
            "Сулакский каньон, древние горные аулы, водопады и кавказская кухня.",
            ["Горы", "История", "Еда", "Отдых и релакс"],
            65000,
        )
        krasnodar_id = await conn.fetchval(
            """
            INSERT INTO regions (name, summary, tags, recommended_budget)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (name) DO UPDATE SET summary = EXCLUDED.summary
            RETURNING region_id
            """,
            "Краснодарский край",
            "Тёплое Чёрное море, набережные, винодельни, предгорья и термальные источники.",
            ["Море", "Еда", "Отдых и релакс", "Активности и спорт"],
            75000,
        )

        # Очистка справочников перед повторным сидингом
        await conn.execute("DELETE FROM cities WHERE region_id IN ($1, $2, $3, $4)", altai_id, karelia_id, dagestan_id, krasnodar_id)
        await conn.execute("DELETE FROM locations WHERE region_id IN ($1, $2, $3, $4)", altai_id, karelia_id, dagestan_id, krasnodar_id)

        # 3. Города по регионам (используются для построения 2-4 вариантов цепочек городов)
        altai_cities = {}
        for cname in ["Майма", "Чемал", "Акташ", "Усть-Кокса"]:
            altai_cities[cname] = await conn.fetchval(
                "INSERT INTO cities (region_id, name) VALUES ($1, $2) RETURNING city_id",
                altai_id,
                cname,
            )

        for cname in ["Петрозаводск", "Сортавала", "Рускеала", "Лахденпохья"]:
            await conn.execute("INSERT INTO cities (region_id, name) VALUES ($1, $2)", karelia_id, cname)

        for cname in ["Махачкала", "Дубки", "Хунзах", "Гуниб"]:
            await conn.execute("INSERT INTO cities (region_id, name) VALUES ($1, $2)", dagestan_id, cname)

        for cname in ["Сочи", "Геленджик", "Абрау-Дюрсо", "Красная Поляна"]:
            await conn.execute("INSERT INTO cities (region_id, name) VALUES ($1, $2)", krasnodar_id, cname)

        # 4. Локации (с временем посещения visit_time_minutes, стоимостью cost и текстовым address)
        cat_nature = await conn.fetchval(
            """
            INSERT INTO location_categories (code, name)
            VALUES ('nature', 'Природа и смотровые')
            ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name
            RETURNING category_id
            """
        )

        loc_chertov = await conn.fetchval(
            """
            INSERT INTO locations (category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING location_id
            """,
            cat_nature,
            altai_id,
            altai_cities["Майма"],
            "Экскурсия на Чёртов палец",
            "Скальный выступ над долиной Катуни с панорамным видом на предгорья Алтая.",
            "Майма",
            "Горный Алтай",
            "Республика Алтай, Майминский район, село Соузга, гора Чёртов палец",
            120,
            4.85,
            0,
        )

        loc_kamysh = await conn.fetchval(
            """
            INSERT INTO locations (category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING location_id
            """,
            cat_nature,
            altai_id,
            altai_cities["Майма"],
            "Экскурсия к Камышлинскому водопаду",
            "Двухкаскадный водопад высотой 12 метров в сосновом лесу на берегу Катуни.",
            "Майма",
            "Горный Алтай",
            "Республика Алтай, Шебалинский район, село Барангол, Камышлинский водопад",
            240,
            4.90,
            500,
        )

        loc_tavda = await conn.fetchval(
            """
            INSERT INTO locations (category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING location_id
            """,
            cat_nature,
            altai_id,
            altai_cities["Майма"],
            "Тавдинские пещеры и смотровая",
            "Карстовый массив из более чем 30 пещер со смотровыми площадками над Катунью.",
            "Майма",
            "Горный Алтай",
            "Алтайский край, Алтайский район, Бирюзовая Катунь, Тавдинские пещеры",
            180,
            4.75,
            1200,
        )

        loc_aya = await conn.fetchval(
            """
            INSERT INTO locations (category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING location_id
            """,
            cat_nature,
            altai_id,
            altai_cities["Майма"],
            "Посещение оз. Ая",
            "Тёплое горное озеро, окружённое скалами и сосновым лесом.",
            "Майма",
            "Горный Алтай",
            "Алтайский край, Алтайский район, посёлок Катунь, озеро Ая",
            60,
            4.70,
            300,
        )

        loc_geyser = await conn.fetchval(
            """
            INSERT INTO locations (category_id, region_id, city_id, name, description, city_name, region_name, address, visit_time_minutes, rating, cost)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            RETURNING location_id
            """,
            cat_nature,
            altai_id,
            altai_cities["Акташ"],
            "Гейзерное озеро в Акташе",
            "Незамерзающее термальное озеро с бирюзовыми узорами на дне.",
            "Акташ",
            "Горный Алтай",
            "Республика Алтай, Улаганский район, село Акташ, Гейзерное озеро",
            150,
            4.95,
            300,
        )

        # Отзывы, особенности и фото для карточек локаций
        for lid, author, txt in [
            (loc_chertov, "Ольга", "Невероятный вид на излучину Катуни, подъём вполне посильный."),
            (loc_kamysh, "Анастасия", "Лучше идти через подвесной мост, водопад очень живописный."),
            (loc_tavda, "Дмитрий", "Удобные деревянные настилы и подсветка внутри пещер."),
            (loc_aya, "Марина", "Приятная прогулка у воды после дороги."),
            (loc_geyser, "Игорь", "Цвет воды фантастический, тропа по настилам удобная."),
        ]:
            await conn.execute(
                "INSERT INTO location_reviews (location_id, author_name, rating, review_text) VALUES ($1, $2, 5, $3)",
                lid,
                author,
                txt,
            )
            await conn.execute(
                "INSERT INTO location_features (location_id, name, value) VALUES ($1, 'Совет', 'Возьмите удобную треккинговую обувь и ветровку')",
                lid,
            )
            await conn.execute(
                "INSERT INTO location_features (location_id, name, value) VALUES ($1, 'Погода', 'Проверяйте прогноз за 2 часа до выезда в горы')",
                lid,
            )

        # 5. Один предзаполненный маршрут в профиле пользователя
        existing_trip = await conn.fetchval("SELECT trip_id FROM trips WHERE user_id = $1 LIMIT 1", user_id)
        if not existing_trip:
            sdate = date(2026, 5, 29)
            edate = sdate + timedelta(days=1)
            trip_id = await conn.fetchval(
                """
                INSERT INTO trips (user_id, region_id, title, region_name, departure_city, transport_name, start_date, end_date, days_count, budget, total_cost, status)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, 2, 120000, 14800, 'saved')
                RETURNING trip_id
                """,
                user_id,
                altai_id,
                "Путешествие на Алтай",
                "Горный Алтай",
                "Славгород",
                "Автомобиль",
                sdate,
                edate,
            )
            d1 = await conn.fetchval(
                "INSERT INTO trip_days (trip_id, day_number, day_date, summary) VALUES ($1, 1, $2, $3) RETURNING day_id",
                trip_id,
                sdate,
                "Прибытие в Майму, Чёртов палец и озеро Ая",
            )
            d2 = await conn.fetchval(
                "INSERT INTO trip_days (trip_id, day_number, day_date, summary) VALUES ($1, 2, $2, $3) RETURNING day_id",
                trip_id,
                edate,
                "Переезд по Чуйскому тракту в Акташ",
            )
            await conn.execute(
                """
                INSERT INTO day_activities (day_id, location_id, custom_title, address, start_time, end_time, visit_time_minutes, order_index, cost)
                VALUES
                    ($1, NULL, 'Выезд из Славгорода и заселение', 'Республика Алтай, село Майма', '08:00', '14:30', 390, 1, 11000),
                    ($1, $2, 'Экскурсия на Чёртов палец', 'Республика Алтай, Майминский район, село Соузга, гора Чёртов палец', '15:00', '17:00', 120, 2, 0),
                    ($1, $3, 'Посещение оз. Ая', 'Алтайский край, Алтайский район, посёлок Катунь, озеро Ая', '17:30', '18:30', 60, 3, 300),
                    ($4, $5, 'Переезд в Акташ и Гейзерное озеро', 'Республика Алтай, Улаганский район, село Акташ, Гейзерное озеро', '10:00', '16:30', 390, 1, 3500)
                """,
                d1,
                loc_chertov,
                loc_aya,
                d2,
                loc_geyser,
            )

        print("Database seeded successfully.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())