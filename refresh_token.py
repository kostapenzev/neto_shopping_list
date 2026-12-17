"""Скрипт для автоматического обновления токена GigaChat.

Использует CLIENT_ID и CLIENT_SECRET для получения нового access_token
через API авторизации GigaChat.
"""

from __future__ import annotations

import base64
import os
import re
import uuid
from dotenv import load_dotenv

load_dotenv()

NGW_URL = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"


def _get_env(key: str) -> str:
    val = os.environ.get(key, "").strip()
    if not val:
        print(f"❌ Не найдена переменная окружения: {key}")
        print("   Проверь файл .env в папке проекта.")
        raise SystemExit(1)
    return val


def refresh_token() -> None:
    import httpx
    import ssl

    client_id = _get_env("GIGACHAT_CLIENT_ID")
    client_secret = _get_env("GIGACHAT_CLIENT_SECRET")

    # Ключ авторизации = Base64(ClientID + ":" + ClientSecret)
    auth_key = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    rq_uid = str(uuid.uuid4())

    print(f"📡 Отправка запроса на {NGW_URL}")
    print(f"   Client ID: {client_id[:10]}...{client_id[-6:]}")
    print(f"   RqUID: {rq_uid}")

    # Создаём SSL-контекст с отключённой проверкой сертификата
    # (GigaChat использует самоподписанный сертификат)
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE

    try:
        response = httpx.post(
            NGW_URL,
            headers={
                "Authorization": f"Basic {auth_key}",
                "RqUID": rq_uid,
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={"scope": "GIGACHAT_API_PERS"},
            timeout=30,
            verify=ssl_context,
        )
    except httpx.ConnectError as exc:
        print(f"❌ Не удалось подключиться к {NGW_URL}")
        print(f"   Проверь интернет-соединение.")
        print(f"   Ошибка: {exc}")
        raise SystemExit(1)
    except httpx.HTTPStatusError as exc:
        print(f"❌ Ошибка HTTP: {exc.response.status_code}")
        print(f"   {exc.response.text}")
        raise SystemExit(1)
    except Exception as exc:
        print(f"❌ Ошибка: {exc}")
        raise SystemExit(1)

    print(f"📥 Ответ: {response.status_code}")

    if response.status_code != 200:
        print(f"❌ Ошибка авторизации: {response.text}")
        raise SystemExit(1)

    data = response.json()
    new_token = data.get("access_token", "")

    if not new_token:
        print(f"❌ В ответе нет access_token. Ответ: {data}")
        raise SystemExit(1)

    print(f"✅ Токен получен: {new_token[:30]}...{new_token[-10:]}")

    # Обновляем .env файл
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    with open(env_path, "r", encoding="utf-8") as f:
        content = f.read()

    pattern = r"(^GIGACHAT_TOKEN=).*"
    updated = re.sub(pattern, rf"\1{new_token}", content, flags=re.MULTILINE)

    with open(env_path, "w", encoding="utf-8") as f:
        f.write(updated)

    print(f"✅ .env обновлён: {env_path}")
    print()
    print("Готово! Теперь запусти приложение:")
    print("  streamlit run streamlit_app.py --server.headless=true")


if __name__ == "__main__":
    refresh_token()
