
import os
import json
import hmac
import hashlib
import time
from urllib.parse import parse_qsl

import requests
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://paint671.github.io"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")


@app.get("/")
def home():
    return {"status": "OVERMODELS server is running"}


def validate_init_data(init_data: str):
    if not BOT_TOKEN:
        raise HTTPException(status_code=500, detail="BOT_TOKEN is missing")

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
            BOT_TOKEN.encode(),
            b"WebAppData",
            hashlib.sha256
        ).digest()

        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            raise ValueError("Invalid hash")

        auth_date = int(parsed.get("auth_date", 0))

        if auth_date == 0 or time.time() - auth_date > 86400:
            raise ValueError("Expired authentication")

        return parsed

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Telegram authentication failed"
        )


@app.post("/upload")
async def upload(
    init_data: str = Form(...),
    application: str = Form(...),
    photos: list[UploadFile] = File(...)
):
    if not BOT_TOKEN or not ADMIN_ID:
        raise HTTPException(status_code=500, detail="Server configuration error")

    validate_init_data(init_data)

    try:
        data = json.loads(application)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid application data")

    if len(photos) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 photos")

    telegram_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    for index, photo in enumerate(photos):
        content = await photo.read()

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail="Photo exceeds 10 MB"
            )

        if not photo.content_type or not photo.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail="Only images are allowed"
            )

        caption = None

        if index == 0:
            caption = (
                "📸 Фотографии кандидата\n\n"
                f"Имя: {data.get('name', '')}\n"
                f"Возраст: {data.get('age', '')}\n"
                f"Город: {data.get('city', '')}\n"
                f"Гражданство: {data.get('citizenship', '')}\n"
                f"Телефон: {data.get('phone', '')}\n"
                f"Рост: {data.get('height', '')} см\n"
                f"Размер одежды: {data.get('clothing', '')}"
            )

        files = {
            "photo": (photo.filename or "photo.jpg", content, photo.content_type)
        }

        payload = {"chat_id": ADMIN_ID}

        if caption:
            payload["caption"] = caption

        try:
            response = requests.post(
                telegram_url,
                data=payload,
                files=files,
                timeout=60
            )

            result = response.json()

            if not result.get("ok"):
                raise HTTPException(
                    status_code=502,
                    detail="Telegram photo delivery failed"
                )

        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=502,
                detail="Photo delivery error"
            )

    return {"status": "success", "photos_uploaded": len(photos)}
