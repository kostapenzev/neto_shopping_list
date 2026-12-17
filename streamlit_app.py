"""Streamlit-приложение «Список покупок по блюду»."""

from __future__ import annotations

import streamlit as st

from llm import (
    APIError,
    ConfigurationError,
    EmptyResponseError,
    FORMAT_LIST,
    FORMAT_LIST_STEPS,
    MAX_INPUT_LENGTH,
    generate_shopping_list,
)

# ---------------------------------------------------------------------------
# Страница и заголовок
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Список покупок", layout="centered")
st.title("🛒 Список покупок по блюду")

# ---------------------------------------------------------------------------
# Боковая панель — подсказка
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        "Введите название блюда, выберите количество порций "
        "и формат вывода."
    )

# ---------------------------------------------------------------------------
# Поля ввода
# ---------------------------------------------------------------------------
dish = st.text_area(
    label="Что приготовить",
    placeholder="Например: борщ, паста карбонара, салат цезарь…",
    height=120,
    key="dish_input",
)

col_people, col_format = st.columns(2)

with col_people:
    people_options = [1, 2, 4, 6]
    people_label = {1: "1", 2: "2", 4: "4", 6: "6"}
    people = st.selectbox(
        label="На сколько человек",
        options=people_options,
        format_func=lambda x: people_label[x],
        index=1,  # по умолчанию 2
        key="people_select",
    )

with col_format:
    format_options = [FORMAT_LIST, FORMAT_LIST_STEPS]
    format_label = {
        FORMAT_LIST: "Список продуктов",
        FORMAT_LIST_STEPS: "Список + шаги",
    }
    selected_format = st.selectbox(
        label="Формат",
        options=format_options,
        format_func=lambda x: format_label[x],
        index=1,
        key="format_select",
    )

# ---------------------------------------------------------------------------
# Валидация
# ---------------------------------------------------------------------------
def _validate(dish_text: str) -> str | None:
    """Возвращает текст сообщения об ошибке или None, если всё ок."""
    stripped = dish_text.strip()
    if not stripped:
        return "Напишите, что хотите приготовить."
    if len(stripped) > MAX_INPUT_LENGTH:
        return "Слишком длинный текст — сократите или разбейте на части."
    return None


# ---------------------------------------------------------------------------
# Обработка нажатия кнопки
# ---------------------------------------------------------------------------
if st.button("Сгенерировать список покупок", type="primary", use_container_width=True):
    error_msg = _validate(dish)
    if error_msg:
        st.error(error_msg)
    else:
        with st.spinner("Обрабатываю запрос…"):
            try:
                result = generate_shopping_list(
                    dish=dish.strip(),
                    people=people,
                    format=selected_format,
                )
                st.success("Готово!")
                st.markdown(result)
            except ConfigurationError:
                st.error("Не настроен доступ к сервису.")
            except APIError as exc:
                st.error(str(exc))
            except EmptyResponseError as exc:
                st.error(str(exc))
            except Exception:
                # Фоллбэк на случай непредвиденной ошибки
                st.error("Не удалось получить ответ. Попробуйте ещё раз.")
