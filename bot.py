import asyncio
import os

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


@router.message(CommandStart())
async def start_handler(message: Message):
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

        "Мы — OverModels, модельное агентство с современным "
        "и честным подходом к индустрии. Работаем с начинающими "
        "и профессиональными моделями, помогая раскрыть потенциал, "
        "создать сильное портфолио и выйти на реальные проекты — "
        "от локальных съёмок до международных контрактов.\n\n"

        "Мы помогаем моделям строить карьеру в России и за её "
        "пределами, сопровождая на пути от первого кастинга до "
        "профессиональных съёмок, рекламных кампаний и других проектов.\n\n"

        "<b>Наш опыт:</b>\n\n"

        "❕ <b>Публикации:</b> Donna, L’amour, GMARO, Fifth, "
        "Bliss, Bloom, Histmodels, Elle China, Artells и другие "
        "печатные и онлайн-издания.\n\n"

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


async def main():
    if not TOKEN:
        raise ValueError("Не задан BOT_TOKEN")

    bot = Bot(token=TOKEN)

    dp.include_router(router)

    print("Бот запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
