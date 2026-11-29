
import os
import json
import hmac
import hashlib
import time
import requests

from urllib.parse import parse_qsl
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://paint671.github.io"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")

def verify_telegram_data(init_data: str):
    if not BOT_TOKEN:
        raise HTTPException(500, "BOT_TOKEN не настроен")

    parsed = dict(parse_qsl(init_data))
    received_hash = parsed.pop("hash", None)

    if not received_hash:
        return False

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
        return False

    auth_date = int(parsed.get("auth_date", 0))

    if time.time() - auth_date > 86400:
        return False

    return True


@app.get("/")
def home():
    return {"status": "OVERMODELS server is running"}


@app.post("/upload")
async def upload_photos(
    init_data: str = Form(...),
    application: str = Form(...),
    photos: list[UploadFile] = File(...)
):
    if not verify_telegram_data(init_data):
        raise HTTPException(403, "Telegram authentication failed")

    if not ADMIN_ID:
        raise HTTPException(500, "ADMIN_ID не настроен")

    if not photos or len(photos) > 5:
        raise HTTPException(400, "Можно загрузить от 1 до 5 фотографий")

    try:
        data = json.loads(application)
    except json.JSONDecodeError:
        raise HTTPException(400, "Некорректная анкета")

    caption = (
        "📸 Фотографии кандидата\n\n"
        f"Имя: {data.get('name', '')}\n"
        f"Телефон: {data.get('phone', '')}\n"
        f"Возраст: {data.get('age', '')}\n"
        f"Город: {data.get('city', '')}"
    )

    for photo in photos:
        if not photo.content_type or not photo.content_type.startswith("image/"):
            raise HTTPException(400, "Можно отправлять только изображения")

    files_data = []

    for photo in photos:
        content = await photo.read()

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(400, "Файл слишком большой (максимум 10 МБ)")

        files_data.append((photo.filename or "photo.jpg", content))

    for i, (filename, content) in enumerate(files_data):
        response = requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto",
            data={
                "chat_id": ADMIN_ID,
                "caption": caption if i == 0 else None,
            },
            files={"photo": (filename, content)},
            timeout=60
        )

        if not response.ok:
            raise HTTPException(500, "Ошибка отправки фото в Telegram")

    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
