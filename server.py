import asyncio
import os
import json
import hmac
import hashlib
import time
import logging
from typing import Literal
from urllib.parse import parse_qsl

import requests
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from bot import main as bot_main

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("overmodels")

app = FastAPI()


@app.on_event("startup")
async def start_telegram_bot():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is missing; Telegram bot polling is not started")
        return

    app.state.bot_task = asyncio.create_task(
        bot_main(),
        name="telegram-bot-polling"
    )
    logger.info("Telegram bot polling task started")


@app.on_event("shutdown")
async def stop_telegram_bot():
    task = getattr(app.state, "bot_task", None)
    if task is None:
        return

    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    logger.info("Telegram bot polling task stopped")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://paint671.github.io",
        "https://overmodels.ru",
        "https://www.overmodels.ru",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

# Администраторы OVERMODELS
ADMIN_IDS = [8408171216, 500745558, 2061876117, 5959266377, 7514619095, 9040651982]

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")


@app.get("/")
def home():
    return {"status": "OVERMODELS server is running"}


def validate_init_data(init_data: str):
    if not BOT_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="BOT_TOKEN is missing"
        )

    try:
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = parsed.pop("hash", None)

        if not received_hash:
            raise ValueError("Missing hash")

        data_check_string = "\n".join(
            f"{key}={value}"
            for key, value in sorted(parsed.items())
        )

        secret_key = hmac.new(
            b"WebAppData",
            BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()

        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            logger.warning("InitData hash mismatch")
            raise ValueError("Invalid hash")

        auth_date = int(parsed.get("auth_date", 0))

        if auth_date <= 0:
            raise ValueError("Invalid auth_date")

        if time.time() - auth_date > 86400:
            raise ValueError("Expired authentication")

        logger.info("InitData validation successful")
        return parsed

    except HTTPException:
        raise

    except Exception as e:
        logger.warning("InitData validation error: %s", str(e))
        raise HTTPException(
            status_code=401,
            detail="Telegram authentication failed"
        )


def send_telegram_message(message_text: str):
    if not BOT_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Server configuration error"
        )

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    failed_admins = []

    for admin_id in ADMIN_IDS:
        try:
            response = requests.post(
                url,
                data={
                    "chat_id": admin_id,
                    "text": message_text
                },
                timeout=30
            )

            result = response.json()

            if not response.ok or not result.get("ok"):
                failed_admins.append(admin_id)
                logger.error(
                    "Telegram message delivery failed for admin %s: %s",
                    admin_id,
                    result
                )

        except Exception as e:
            failed_admins.append(admin_id)
            logger.error(
                "Telegram message delivery error for admin %s: %s",
                admin_id,
                str(e)
            )

    if failed_admins:
        logger.error(
            "Message delivery failed for admins: %s",
            failed_admins
        )
        raise HTTPException(
            status_code=502,
            detail="Не удалось доставить сообщение всем администраторам"
        )


def send_feedback_to_admins(message_text: str):
    send_telegram_message(message_text)


def send_telegram_photos(photo_contents):
    if not BOT_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Server configuration error"
        )

    telegram_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"
    failed_admins = []

    for admin_id in ADMIN_IDS:
        for photo in photo_contents:
            try:
                files = {
                    "photo": (
                        photo["filename"],
                        photo["content"],
                        photo["content_type"]
                    )
                }

                response = requests.post(
                    telegram_url,
                    data={"chat_id": admin_id},
                    files=files,
                    timeout=60
                )

                result = response.json()

                if not response.ok or not result.get("ok"):
                    failed_admins.append(admin_id)
                    logger.error(
                        "Telegram photo delivery failed for admin %s: %s",
                        admin_id,
                        result
                    )

            except Exception as e:
                failed_admins.append(admin_id)
                logger.error(
                    "Telegram photo delivery error for admin %s: %s",
                    admin_id,
                    str(e)
                )

    if failed_admins:
        logger.error(
            "Photo delivery failed for admins: %s",
            failed_admins
        )
        raise HTTPException(
            status_code=502,
            detail="Не удалось доставить фотографии всем администраторам"
        )


def save_application_to_supabase(data):
    if not SUPABASE_URL or not SUPABASE_KEY:
        logger.error("Supabase configuration is missing")
        raise HTTPException(
            status_code=500,
            detail="Database configuration error"
        )

    url = f"{SUPABASE_URL.rstrip('/')}/rest/v1/applications"

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal"
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=30
        )

        if not response.ok:
            logger.error(
                "Supabase insert failed: %s %s",
                response.status_code,
                response.text
            )
            raise HTTPException(
                status_code=502,
                detail="Database save failed"
            )

    except HTTPException:
        raise

    except Exception as e:
        logger.error("Supabase connection error: %s", str(e))
        raise HTTPException(
            status_code=502,
            detail="Database connection failed"
        )


class FeedbackRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    height: str = Field(min_length=1, max_length=10)
    age: str = Field(min_length=1, max_length=3)
    phone: str = Field(min_length=5, max_length=30)
    telegram: str = Field(min_length=2, max_length=50)
    contact_method: Literal["Telegram", "Телефон"]
    consent: bool
    website: str = Field(default="", max_length=200)


@app.post("/feedback")
def feedback(data: FeedbackRequest):
    if not data.consent:
        raise HTTPException(
            status_code=400,
            detail="Необходимо согласие на обработку персональных данных"
        )

    if data.website.strip():
        raise HTTPException(
            status_code=400,
            detail="Invalid submission"
        )

    message_text = (
        "📩 НОВАЯ ЗАЯВКА С САЙТА OVERMODELS\n\n"
        f"👤 Имя: {data.name.strip()}\n"
        f"📏 Рост: {data.height.strip()} см\n"
        f"🎂 Возраст: {data.age.strip()}\n"
        f"📞 Телефон: {data.phone.strip()}\n"
        f"✈️ Telegram: {data.telegram.strip()}\n"
        f"💬 Предпочтительный способ связи: {data.contact_method}\n"
        "☑️ Согласие на обработку персональных данных: Да"
    )

    send_feedback_to_admins(message_text)

    return {"status": "success"}


@app.post("/upload")
async def upload(
    init_data: str = Form(...),
    application: str = Form(...),
    photos: list[UploadFile] = File(default=[])
):
    if not BOT_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="Server configuration error"
        )

    validated_data = validate_init_data(init_data)

    try:
        data = json.loads(application)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid application data"
        )

    if len(photos) > 5:
        raise HTTPException(
            status_code=400,
            detail="Maximum 5 photos"
        )

    # Проверяем обязательные поля новой анкеты
    telegram = str(data.get("telegram") or "").strip()
    contact_method = str(data.get("contact_method") or "").strip()

    if not telegram:
        raise HTTPException(
            status_code=400,
            detail="Не указан Telegram username"
        )

    if len(telegram) > 50:
        raise HTTPException(
            status_code=400,
            detail="Telegram username слишком длинный"
        )

    if contact_method not in ("Telegram", "Телефон"):
        raise HTTPException(
            status_code=400,
            detail="Выберите корректный способ связи"
        )

    if not data.get("consent"):
        raise HTTPException(
            status_code=400,
            detail="Необходимо согласие на обработку персональных данных"
        )

    # Получаем Telegram ID пользователя из проверенных initData
    telegram_id = None

    try:
        user_data = json.loads(validated_data.get("user", "{}"))
        telegram_id = user_data.get("id")
    except Exception:
        logger.warning("Could not extract Telegram user ID")

    # Проверяем и читаем фотографии
    photo_contents = []

    for photo in photos:
        content = await photo.read()

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail="Photo exceeds 10 MB"
            )

        if (
            not photo.content_type
            or not photo.content_type.startswith("image/")
        ):
            raise HTTPException(
                status_code=400,
                detail="Only images are allowed"
            )

        photo_contents.append({
            "filename": photo.filename or "photo.jpg",
            "content": content,
            "content_type": photo.content_type
        })

    # Формируем запись в Supabase
    database_record = {
        "telegram_id": telegram_id,
        "name": data.get("name"),
        "age": data.get("age"),
        "city": data.get("city"),
        "citizenship": data.get("citizenship"),
        "phone": data.get("phone"),
        "telegram": telegram,
        "contact_method": contact_method,
        "height": data.get("height"),
        "clothing": data.get("clothing"),
        "portfolio": data.get("portfolio"),
        "source": data.get("source", "unknown"),
        "photo_count": len(photo_contents),
        "consent": bool(data.get("consent"))
    }

    save_application_to_supabase(database_record)

    # Формируем уведомление для всех администраторов
    application_text = (
        "📩 НОВАЯ АНКЕТА OVERMODELS\n\n"
        f"👤 Имя: {data.get('name', '')}\n"
        f"🎂 Возраст: {data.get('age', '')}\n"
        f"📍 Город: {data.get('city', '')}\n"
        f"🌍 Гражданство: {data.get('citizenship', '')}\n"
        f"📞 Телефон: {data.get('phone', '')}\n"
        f"✈️ Telegram: {telegram}\n"
        f"💬 Предпочтительный способ связи: {contact_method}\n"
        f"📏 Рост: {data.get('height', '')} см\n"
        f"👕 Размер одежды: {data.get('clothing', '')}\n"
        f"🔗 Портфолио: {data.get('portfolio') or 'Не указано'}\n"
        f"📸 Фотографий: {len(photo_contents)}\n"
        "☑️ Согласие: Да"
    )

    send_telegram_message(application_text)

    # Отправляем фотографии всем администраторам
    if photo_contents:
        send_telegram_photos(photo_contents)

    return {
        "status": "success",
        "photos_uploaded": len(photo_contents)
    }
