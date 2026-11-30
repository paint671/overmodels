
import asyncio
import os
from datetime import datetime, timezone

import requests

from aiogram import Bot, Dispatcher, Router
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
    CallbackQuery
)

TOKEN = os.getenv("BOT_TOKEN")

# Администраторы OVERMODELS
ADMIN_IDS = [8408171216, 500745558]

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

dp = Dispatcher()
router = Router()


def main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📋 Заполнить анкету",
                    web_app=WebAppInfo(
                        url="https://paint671.github.io/overmodels/?v=5"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="ℹ️ О агентстве",
                    callback_data="about"
                )
            ]
        ]
    )


def supabase_headers():
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json"
    }


def save_visit(telegram_id, source):
    url = f"{SUPABASE_URL}/rest/v1/bot_visits"

    data = {
        "telegram_id": telegram_id,
        "last_start_at": datetime.now(timezone.utc).isoformat(),
        "source": source
    }

    headers = supabase_headers()
    headers["Prefer"] = "resolution=merge-duplicates,return=minimal"

    response = requests.post(
        url,
        params={"on_conflict": "telegram_id"},
        headers=headers,
        json=data,
        timeout=15
    )

    response.raise_for_status()


def get_data(table, select="*"):
    url = f"{SUPABASE_URL}/rest/v1/{table}"

    response = requests.get(
        url,
        params={"select": select},
        headers=supabase_headers(),
        timeout=15
    )

    response.raise_for_status()
    return response.json()


@router.message(CommandStart())
async def start_handler(message: Message):

    parts = message.text.split(maxsplit=1)
    source = parts[1] if len(parts) > 1 else "organic"

    try:
        save_visit(message.from_user.id, source)
    except Exception as e:
        print(f"Ошибка сохранения посещения: {e}")

    await message.answer(
        "Привет! 👋\n\n"
        "Добро пожаловать в кастинг-бот OVERMODELS.\n\n"
        "Здесь ты можешь оставить заявку, чтобы мы рассмотрели "
        "твою кандидатуру для рекламных проектов, мероприятий "
        "и промо-акций.\n\n"
        "Нажми кнопку ниже, чтобы начать.",
        reply_markup=main_keyboard()
    )


@router.callback_query(lambda query: query.data == "about")
async def about_handler(query: CallbackQuery):

    await query.answer()

    await query.message.answer(
        "ℹ️ <b>Об агентстве OverModels</b>\n\n"

        "Мы — OverModels, модельное агентство с современным и "
        "честным подходом к индустрии. Работаем с начинающими "
        "и профессиональными моделями, помогая раскрыть потенциал, "
        "создать сильное портфолио и выйти на реальные проекты — "
        "от локальных съёмок до международных контрактов.\n\n"

        "Мы помогаем моделям строить карьеру в России и за её "
        "пределами, сопровождая на пути от первого кастинга до "
        "профессиональных съёмок, рекламных кампаний и других проектов.\n\n"

        "<b>Наш опыт:</b>\n\n"

        "❕ <b>Публикации:</b> Donna, L’amour, GMARO, Fifth, Bliss, "
        "Bloom, Histmodels, Elle China, Artells и другие печатные "
        "и онлайн-издания.\n\n"

        "❕ <b>Кино и телевизионные проекты:</b> «Свои», "
        "«Капитанская дочь», «Новогодняя сказка», «Слепой», "
        "«Изгой-3», «Шеф-8», «Спящая Красавица», сказка «Садко», "
        "сериал «Нейровася», проекты «Живая», «Сеня боится спать», "
        "сериал «ГОП», сериал «Летучий отряд», проект «Война и мир».\n\n"

        "❕ <b>Бренды и коммерческие проекты:</b> SodaModa, The U, "
        "Mixit, Цвети&Люби, Treshannet Shop, Pochinskiy Live, "
        "ya_rent_spb, Elena Clothes, Souvenir, Eleh, ofrelcosmetic, "
        "More Love, Katya Anderzhanova, кафе Пян-Се, Густрограмм, "
        "«MELDEY ВЫШЕ НЕБА», Lamoda, Estel и другие.\n\n"

        "Мы открыты к новым лицам, идеям и сотрудничеству. "
        "У каждого есть возможность начать свой путь в индустрии "
        "вместе с OverModels.",

        parse_mode="HTML",
        reply_markup=main_keyboard()
    )


@router.message(lambda message: message.text == "/id")
async def id_handler(message: Message):

    await message.answer(
        f"Твой Telegram ID: {message.from_user.id}"
    )


@router.message(lambda message: message.text == "/stats")
async def stats_handler(message: Message):

    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ Доступ запрещён.")
        return

    try:

        visits = get_data("bot_visits")
        applications = get_data("applications")

        now = datetime.now(timezone.utc)

        def parse_date(value):
            if not value:
                return None

            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        today_start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

        week_start = now.timestamp() - 7 * 86400
        month_start = now.timestamp() - 30 * 86400

        visits_today = [
            v for v in visits
            if parse_date(v["first_start_at"]) >= today_start
        ]

        visits_7 = [
            v for v in visits
            if parse_date(v["first_start_at"]).timestamp() >= week_start
        ]

        visits_30 = [
            v for v in visits
            if parse_date(v["first_start_at"]).timestamp() >= month_start
        ]

        applications_today = [
            a for a in applications
            if parse_date(a["created_at"]) >= today_start
        ]

        applications_7 = [
            a for a in applications
            if parse_date(a["created_at"]).timestamp() >= week_start
        ]

        applications_30 = [
            a for a in applications
            if parse_date(a["created_at"]).timestamp() >= month_start
        ]

        total_visits = len(visits)
        total_applications = len(applications)

        submitted_ids = {
            str(a["telegram_id"])
            for a in applications
            if a.get("telegram_id") is not None
        }

        visited_ids = {
            str(v["telegram_id"])
            for v in visits
            if v.get("telegram_id") is not None
        }

        not_submitted = visited_ids - submitted_ids

        def conversion(v, a):
            if v == 0:
                return 0

            return round(a / v * 100, 1)

        total_photos = sum(
            int(a.get("photo_count") or 0)
            for a in applications
        )

        sources = {}

        for v in visits:
            source = v.get("source") or "organic"
            sources[source] = sources.get(source, 0) + 1

        source_text = "\n".join(
            f"• {source}: {count}"
            for source, count in sorted(
                sources.items(),
                key=lambda item: item[1],
                reverse=True
            )
        ) or "Нет данных"

        text = (
            "📊 <b>СТАТИСТИКА OVERMODELS</b>\n\n"

            "👥 <b>Запуски бота</b>\n"
            f"Всего: {total_visits}\n"
            f"Сегодня: {len(visits_today)}\n"
            f"7 дней: {len(visits_7)}\n"
            f"30 дней: {len(visits_30)}\n\n"

            "📝 <b>Заявки</b>\n"
            f"Всего: {total_applications}\n"
            f"Сегодня: {len(applications_today)}\n"
            f"7 дней: {len(applications_7)}\n"
            f"30 дней: {len(applications_30)}\n\n"

            "📈 <b>Конверсия</b>\n"
            f"Общая: {conversion(total_visits, total_applications)}%\n\n"

            "👤 <b>Без заявки</b>\n"
            f"Пользователей: {len(not_submitted)}\n\n"

            "📸 <b>Фотографии</b>\n"
            f"Всего: {total_photos}\n\n"

            "📢 <b>Источники запусков</b>\n"
            f"{source_text}"
        )

        await message.answer(
            text,
            parse_mode="HTML"
        )

    except Exception as e:

        print(f"Ошибка статистики: {e}")

        await message.answer(
            "❌ Не удалось получить статистику.\n"
            "Проверь подключение к Supabase."
        )


async def main():

    if not TOKEN:
        raise ValueError("Не задан BOT_TOKEN")

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError(
            "Не заданы SUPABASE_URL и SUPABASE_KEY"
        )

    bot = Bot(token=TOKEN)

    dp.include_router(router)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
