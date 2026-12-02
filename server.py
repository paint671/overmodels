            )
            raise HTTPException(
                status_code=502,
                detail="Telegram message delivery failed"
            )


def send_feedback_to_admins(message_text: str):
    """Отправляет заявку обратной связи всем администраторам."""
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
                timeout=20
            )
            result = response.json()

            if not response.ok or not result.get("ok"):
                failed_admins.append(admin_id)
                logger.error(
                    "Feedback delivery failed for admin %s",
                    admin_id
                )
        except Exception as e:
            failed_admins.append(admin_id)
            logger.error(
                "Feedback delivery error for admin %s: %s",
                admin_id,
                str(e)
            )

    if failed_admins:
        # Не считаем отправку успешной, если хотя бы один администратор
        # не получил заявку.
        logger.error(
            "Feedback was not delivered to all admins; failed IDs: %s",
            failed_admins
        )
        raise HTTPException(
            status_code=502,
            detail="Не удалось доставить заявку всем получателям Telegram"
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
                "Supabase insert failed: %s",
                response.status_code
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


# Новая форма обратной связи с сайта OVERMODELS.
class FeedbackRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    height: str = Field(min_length=1, max_length=10)
    age: str = Field(min_length=1, max_length=3)
    phone: str = Field(min_length=5, max_length=30)
    telegram: str = Field(min_length=2, max_length=50)
    contact_method: Literal["Telegram", "Телефон"]
    consent: bool
    # Скрытое поле-ловушка от простых спам-ботов.
    website: str = Field(default="", max_length=200)


@app.post("/feedback")
def feedback(data: FeedbackRequest):
    if not data.consent:
        raise HTTPException(
            status_code=400,
            detail="Необходимо согласие на обработку персональных данных"
        )

    if data.website.strip():
        # Молча отклоняем автоматическую отправку, заполнившую honeypot.
        raise HTTPException(status_code=400, detail="Invalid submission")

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
