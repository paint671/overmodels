def validate_init_data(init_data: str):
    if not BOT_TOKEN:
        raise HTTPException(status_code=500, detail="BOT_TOKEN is missing")

    try:
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))

        received_hash = parsed.pop("hash", None)

        # Исключаем подпись для сторонней проверки из HMAC-строки
        parsed.pop("signature", None)

        if not received_hash:
            raise ValueError("Missing hash")

        data_check_string = "\n".join(
            f"{key}={value}" for key, value in sorted(parsed.items())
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

        if auth_date <= 0 or time.time() - auth_date > 86400:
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
