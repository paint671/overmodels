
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
ADMIN_IDS = [8408171216, 500745558, 2061876117, 5959266377, 7514619095]

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

dp = Dispatcher()
router = Router()


def main_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Записаться на кастинг 🖤",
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


def parse_date(value):
    if not value:
        return None

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if result.tzinfo is None:
            result = result.replace(tzinfo=timezone.utc)

        return result

    except (ValueError, TypeError):
        return None


@router.message(CommandStart())
async def start_handler(message: Message):

    parts = message.text.split(maxsplit=1)
    source = parts[1] if len(parts) > 1 else "organic"

    try:
        save_visit(message.from_user.id, source)
    except Exception as e:
        print(f"Ошибка сохранения посещения: {e}")

    await message.answer(
        "Привет! 🖤\n\n"
        "Ты на странице кастинга OverModels.\n\n"
        "Мы ищем новые лица для модельных, рекламных и творческих "
        "проектов в Санкт-Петербурге.\n\n"
        "У нас нет единого стандарта внешности — нам интересны "
        "индивидуальность, характер и разные типажи. Опыт работы "
        "моделью не обязателен.\n\n"
        "Как проходит отбор?\n\n"
        "1. Ты заполняешь анкету и прикрепляешь фотографии.\n"
        "2. Команда OverModels знакомится с твоей заявкой и оценивает "
        "соответствие нашим направлениям.\n"
        "3. Если твой типаж и потенциал подходят для наших проектов, "
        "мы свяжемся с тобой и расскажем о дальнейших шагах.\n\n"
        "Мы внимательно рассматриваем каждую заявку, поэтому "
        "постарайся заполнить анкету максимально подробно.\n\n"
        "Возможно, именно ты станешь новым лицом OverModels.\n\n"
        "Готов(а) попробовать? ✨",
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

        today_start = now.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )

        week_start = now.timestamp() - 7 * 86400
        month_start = now.timestamp() - 30 * 86400

        # Все уникальные пользователи бота
        visited_ids = {
            str(v["telegram_id"])
            for v in visits
            if v.get("telegram_id") is not None
        }

        # Все уникальные пользователи, отправившие хотя бы одну анкету
        submitted_ids = {
            str(a["telegram_id"])
            for a in applications
            if a.get("telegram_id") is not None
        }

        # Пользователи, которые запускали бота,
        # но не отправили ни одной анкеты
        not_submitted = visited_ids - submitted_ids

        # Количество уникальных заявителей
        unique_applicants = visited_ids & submitted_ids

        total_users = len(visited_ids)
        total_applications = len(applications)
        total_applicants = len(unique_applicants)
        total_without_application = len(not_submitted)

        # Активность по последнему запуску.
        # Это не общее число запусков, а число уникальных
        # пользователей, заходивших в соответствующий период.
        active_today = set()
        active_7 = set()
        active_30 = set()

        for v in visits:
            telegram_id = v.get("telegram_id")
            last_start = parse_date(v.get("last_start_at"))

            if telegram_id is None or last_start is None:
                continue

            user_id = str(telegram_id)

            if last_start >= today_start:
                active_today.add(user_id)

            if last_start.timestamp() >= week_start:
                active_7.add(user_id)

            if last_start.timestamp() >= month_start:
                active_30.add(user_id)

        # Заявки по дате создания
        applications_today = []
        applications_7 = []
        applications_30 = []

        applicants_today = set()
        applicants_7 = set()
        applicants_30 = set()

        for a in applications:
            created_at = parse_date(a.get("created_at"))

            if created_at is None:
                continue

            telegram_id = a.get("telegram_id")
            user_id = str(telegram_id) if telegram_id is not None else None

            if created_at >= today_start:
                applications_today.append(a)
                if user_id:
                    applicants_today.add(user_id)

            if created_at.timestamp() >= week_start:
                applications_7.append(a)
                if user_id:
                    applicants_7.add(user_id)

            if created_at.timestamp() >= month_start:
                applications_30.append(a)
                if user_id:
                    applicants_30.add(user_id)

        # Конверсия считается по людям, а не по количеству анкет
        conversion = (
            round(total_applicants / total_users * 100, 1)
            if total_users else 0
        )

        total_photos = sum(
            int(a.get("photo_count") or 0)
            for a in applications
        )

        # Источники: распределение уникальных пользователей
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

        avg_applications = (
            round(total_applications / total_applicants, 2)
            if total_applicants else 0
        )

        text = (
            "📊 <b>СТАТИСТИКА OVERMODELS</b>\n\n"

            "👥 <b>Пользователи</b>\n"
            f"Всего уникальных: {total_users}\n"
            f"Активны сегодня: {len(active_today)}\n"
            f"Активны за 7 дней: {len(active_7)}\n"
            f"Активны за 30 дней: {len(active_30)}\n\n"

            "📝 <b>Заявки</b>\n"
            f"Всего анкет: {total_applications}\n"
            f"Сегодня: {len(applications_today)}\n"
            f"За 7 дней: {len(applications_7)}\n"
            f"За 30 дней: {len(applications_30)}\n\n"

            "🙋 <b>Заявители</b>\n"
            f"Уникальных заявителей: {total_applicants}\n"
            f"Без заявок: {total_without_application}\n"
            f"Среднее анкет на заявителя: {avg_applications}\n\n"

            "📈 <b>Конверсия</b>\n"
            f"Пользователей с заявкой: {conversion}%\n\n"

            "📸 <b>Фотографии</b>\n"
            f"Всего получено: {total_photos}\n\n"

            "📢 <b>Источники пользователей</b>\n"
            f"{source_text}\n\n"

            "ℹ️ <i>Пользователи — уникальные Telegram ID. "
            "Активность считается по последнему запуску бота. "
            "Заявки считаются отдельно от количества заявителей.</i>"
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
