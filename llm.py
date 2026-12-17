"""Модуль обработчика вызова GigaChat API.

Формирует промпт, вызывает модель, возвращает чистый текст результата.
Все ошибки преобразуются в исключения с понятными сообщениями.
"""

from __future__ import annotations

import os
from typing import Optional

from dotenv import load_dotenv
from gigachat import GigaChat
from gigachat.models.chat import Messages
from gigachat.resources.chat import Chat

load_dotenv()

# Максимальная длина ввода в символах
MAX_INPUT_LENGTH = 500

# Форматы ответа
FORMAT_LIST = "Список продуктов"
FORMAT_LIST_STEPS = "Список + шаги"


def _get_credentials() -> tuple[str, str, str]:
    """Возвращает учётные данные GigaChat из переменных окружения.

    Ожидаются: GIGACHAT_CLIENT_ID, GIGACHAT_CLIENT_SECRET, GIGACHAT_TOKEN.
    """
    client_id = os.environ.get("GIGACHAT_CLIENT_ID", "")
    client_secret = os.environ.get("GIGACHAT_CLIENT_SECRET", "")
    token = os.environ.get("GIGACHAT_TOKEN", "")

    if not client_id or not client_secret or not token:
        raise ConfigurationError(
            "Не настроен доступ к сервису. "
            "Установите переменные окружения GIGACHAT_CLIENT_ID, "
            "GIGACHAT_CLIENT_SECRET, GIGACHAT_TOKEN."
        )
    return client_id, client_secret, token


class ConfigurationError(Exception):
    """Ошибка настройки / авторизации."""


class APIError(Exception):
    """Ошибка вызова API (серверная или сетевая)."""


class EmptyResponseError(Exception):
    """Пустой или невалидный ответ от модели."""


def _build_prompt(dish: str, people: int, format: str) -> str:
    """Формирует системный + пользовательский промпт для модели."""
    system = (
        "Ты — помощник, который составляет списки покупок для блюд. "
        "Отвечай только списком продуктов (по строке на продукт). "
        "Если выбран формат 'Список + шаги', после списка добавь "
        "5–8 коротких шагов приготовления. "
        "Не добавляй приветствий и пояснений."
    )
    user = (
        f"Блюдо: {dish}\n"
        f"Количество порций: {people}\n"
        f"Формат: {format}\n\n"
        f"Составь список покупок и (при необходимости) шаги приготовления."
    )
    return system, user


def generate_shopping_list(
    dish: str,
    people: int,
    format: str,
) -> str:
    """Вызывает GigaChat API и возвращает результат.

    Parameters
    ----------
    dish : str
        Название блюда или описание запроса.
    people : int
        Количество порций (1, 2, 4 или 6).
    format : str
        Один из FORMAT_LIST / FORMAT_LIST_STEPS.

    Returns
    -------
    str
        Сформированный ответ модели.

    Raises
    ------
    ConfigurationError
        Не настроены учётные данные.
    APIError
        Ошибка сети / сервера / таймаут.
    EmptyResponseError
        Модель вернула пустой ответ.
    """
    system_prompt, user_prompt = _build_prompt(dish, people, format)

    client_id, client_secret, token = _get_credentials()

    try:
        with GigaChat(
            credentials=token,
            scope="GIGACHAT_API_PERS",
            model="GigaChat-3-Lightning",
            verify_ssl_certs=False,
        ) as chat:
            response = chat.chat(
                Chat(
                    messages=[
                        Messages(role="system", content=system_prompt),
                        Messages(role="user", content=user_prompt),
                    ]
                )
            )
    except ConfigurationError:
        raise
    except Exception as exc:
        # Перехватываем все исключения сетевого уровня / авторизации
        raise APIError("Сервис временно недоступен. Попробуйте позже.") from exc

    # Извлекаем текст из ответа
    if not response or not response.choices:
        raise EmptyResponseError(
            "Пустой ответ модели. Попробуйте переформулировать вопрос."
        )

    content = response.choices[0].message.content
    if not content or not content.strip():
        raise EmptyResponseError(
            "Пустой ответ модели. Попробуйте переформулировать вопрос."
        )

    return content.strip()
