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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("overmodels")

app = FastAPI()

# Разрешённые сайты, с которых можно отправлять запросы.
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
ADMIN_IDS = [8408171216, 500745558]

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
