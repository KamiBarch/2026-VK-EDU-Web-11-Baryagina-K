import time

import jwt
import requests
from django.conf import settings


def generate_connection_token(user_id: int | None, ttl_seconds: int = 3600) -> str:
    payload = {
        "sub": str(user_id) if user_id is not None else "",
        "exp": int(time.time()) + ttl_seconds,
    }
    return jwt.encode(payload, settings.CENTRIFUGO_TOKEN_SECRET, algorithm="HS256")


def publish_to_channel(channel: str, data: dict) -> None:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"apikey {settings.CENTRIFUGO_API_KEY}",
    }
    response = requests.post(
        f"{settings.CENTRIFUGO_API_URL.rstrip('/')}/publish",
        json={"channel": channel, "data": data},
        headers=headers,
        timeout=5,
    )
    response.raise_for_status()
    body = response.json()
    if body.get("error"):
        raise RuntimeError(f"Centrifugo error: {body['error']}")