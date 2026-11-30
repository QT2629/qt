# Кнопка «🌐 Открыть сайт» (Mini App внутри Telegram: вход без пароля, избранное) — чтобы сайт был на виду
# под ключевыми ответами бота, а не прятался в одной маленькой кнопке у поля ввода.
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import config

LABEL = ("🌐 Открыть сайт: все вузы и пороги", "🌐 Сайт: барлық ЖОО және шектер")
LABEL_UNI = ("🌐 Этот вуз на сайте", "🌐 Бұл ЖОО сайтта")


def row(lang: str, path: str = "/", label: str | None = None) -> list | None:
    """Ряд с одной кнопкой, открывающей страницу сайта внутри Telegram; None, если адрес сайта не задан."""
    if not config.SITE_URL:
        return None
    text = label or LABEL[lang == "kz"]
    return [InlineKeyboardButton(text, web_app=WebAppInfo(url=config.SITE_URL + path))]


def uni_row(lang: str, slug: str) -> list | None:
    return row(lang, f"/vuz/{slug}/", LABEL_UNI[lang == "kz"])


def add(markup: InlineKeyboardMarkup | None, lang: str, path: str = "/") -> InlineKeyboardMarkup | None:
    """Добавляет ряд с сайтом внизу клавиатуры (или создаёт клавиатуру из одной кнопки)."""
    extra = row(lang, path)
    if not extra:
        return markup
    rows = [list(r) for r in markup.inline_keyboard] if markup else []
    if any(getattr(b, "web_app", None) and b.web_app.url.rstrip("/") == config.SITE_URL for r in rows for b in r):
        return markup  # уже есть такая кнопка
    return InlineKeyboardMarkup(rows + [extra])
