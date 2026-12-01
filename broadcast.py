"""Автоматическая рассылка всем пользователям бота: понедельник и пятница, 10:00 по Алматы.
Понедельник — ближайшая дата ЕНТ и идея на неделю, пятница — ближайшая дата ЕНТ и задание на выходные.
Отписка: кнопка под сообщением или /news (включить обратно — тоже /news)."""
import asyncio
import logging
from datetime import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import Forbidden, RetryAfter, TelegramError
from telegram.ext import ContextTypes

import profiles
import sitebtn

logger = logging.getLogger(__name__)

MON, FRI = 0, 4

TIPS = {
    "ru": [
        "составь список из 4 вузов: одна мечта, два реальных варианта и один запасной. Раздел «Мои 4 выбора» покажет шанс на грант по каждому.",
        "проверь вуз перед подачей документов: есть ли нужная программа и какие пороги грантов по её группам. Кнопка «Проверить вуз» в боте.",
        "внеси в профиль результат последнего пробного теста: бот построит график роста баллов.",
        "посмотри программы выбранной группы на сайте и добавь понравившиеся в избранное, потом сравнишь их спокойно.",
    ],
    "kz": [
        "4 ЖОО тізімін жасаңыз: бір арман, екі нақты нұсқа және бір қосымша. «Менің 4 таңдауым» бөлімі әрқайсысы бойынша грант мүмкіндігін көрсетеді.",
        "құжат тапсырар алдында ЖОО-ны тексеріңіз: қажетті бағдарлама бар ма және оның топтары бойынша грант шектері қандай. Боттағы «ЖОО тексеру» түймесі.",
        "соңғы сынақ тест нәтижесін профильге енгізіңіз: бот балл өсімінің графигін құрады.",
        "таңдаған топтың бағдарламаларын сайттан қарап, ұнағандарын таңдаулыға қосыңыз, кейін жайлап салыстырасыз.",
    ],
}
TASKS = {
    "ru": [
        "реши один пробный тест на время и внеси баллы в профиль.",
        "повтори одну самую слабую тему по профильному предмету: хватит и часа.",
        "обсуди с родителями список вузов и проверь на сайте, какие программы и сроки подходят.",
        "проверь в профиле даты ЕНТ и время сдачи: бот напомнит за неделю, за 3 дня, за день и за 2 часа.",
    ],
    "kz": [
        "бір сынақ тестті уақытқа шешіп, баллды профильге енгізіңіз.",
        "бейіндік пәннің ең әлсіз бір тақырыбын қайталаңыз: бір сағат жеткілікті.",
        "ЖОО тізімін ата-анаңызбен талқылап, сайттан қай бағдарлама мен мерзім сәйкес келетінін тексеріңіз.",
        "профильде ҰБТ күндері мен уақытын тексеріңіз: бот бір апта, 3 күн, бір күн және 2 сағат қалғанда еске салады.",
    ],
}
HEAD = {
    "ru": {MON: "☀️ <b>Новая неделя!</b>", FRI: "🎉 <b>Пятница!</b>"},
    "kz": {MON: "☀️ <b>Жаңа апта!</b>", FRI: "🎉 <b>Жұма!</b>"},
}
LABEL = {
    "ru": {MON: "💡 Идея на неделю: ", FRI: "📝 На выходные: "},
    "kz": {MON: "💡 Аптаға идея: ", FRI: "📝 Демалысқа: "},
}
OFF = {"ru": ("🔕 Не присылать такие сообщения", "Отключить рассылку можно командой /news."),
       "kz": ("🔕 Мұндай хабарламаларды жібермеу", "Таратуды /news командасымен өшіруге болады.")}
NOW_OFF = {"ru": "Хорошо, больше не присылаю понедельничные и пятничные сообщения. Вернуть: /news.",
           "kz": "Жақсы, дүйсенбі мен жұма хабарламаларын енді жібермеймін. Қайта қосу: /news."}
NOW_ON = {"ru": "Готово, по понедельникам и пятницам в 10:00 снова пришлю сообщение. Отключить: /news.",
          "kz": "Дайын, дүйсенбі мен жұма күндері сағат 10:00-де хабарлама жіберемін. Өшіру: /news."}


def build(lang: str, weekday: int, countdown: str, week: int):
    """Текст и клавиатура рассылки; пункты идей и заданий меняются по неделям."""
    lang = "kz" if lang == "kz" else "ru"
    pool = TIPS[lang] if weekday == MON else TASKS[lang]
    parts = [HEAD[lang][weekday]]
    if countdown:
        parts.append(countdown)
    parts.append(LABEL[lang][weekday] + pool[week % len(pool)])
    parts.append(OFF[lang][1])
    rows = []
    if site := sitebtn.row(lang):
        rows.append(site)
    rows.append([InlineKeyboardButton(OFF[lang][0], callback_data="nw:off")])
    return "\n\n".join(parts), InlineKeyboardMarkup(rows)


async def send_all(context: ContextTypes.DEFAULT_TYPE, countdown_fn) -> None:
    """Запускается по понедельникам и пятницам в 10:00 по Алматы (расписание — в bot.py)."""
    now = datetime.now(profiles.ALMATY_TZ)
    if now.weekday() not in (MON, FRI):
        return
    today = now.date().isoformat()
    week = now.isocalendar()[1]
    sent = skipped = 0
    for user_id, data in list(context.application.user_data.items()):
        lang = data.get("lang")
        if not lang or data.get("news_off") or data.get("news_last") == today:
            skipped += 1
            continue
        text, kb = build(lang, now.weekday(), countdown_fn(lang), week)
        try:
            try:
                await context.bot.send_message(user_id, text, reply_markup=kb, parse_mode="HTML")
            except RetryAfter as e:
                await asyncio.sleep(e.retry_after + 1)
                await context.bot.send_message(user_id, text, reply_markup=kb, parse_mode="HTML")
            sent += 1
        except Forbidden:  # заблокировал бота — больше не пишем
            data["news_off"] = True
        except TelegramError as e:
            logger.warning("Рассылка: не отправилось %s: %s", user_id, e)
            continue
        data["news_last"] = today
        context.application.mark_data_for_update_persistence(user_ids=[user_id])
        await asyncio.sleep(0.05)  # не больше ~20 сообщений в секунду
    logger.info("Рассылка (%s): отправлено %s, пропущено %s", today, sent, skipped)


async def toggle(update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/news — включить или выключить рассылку."""
    lang = context.user_data.get("lang", "ru")
    lang = "kz" if lang == "kz" else "ru"
    off = not context.user_data.get("news_off")
    context.user_data["news_off"] = off
    await update.message.reply_text((NOW_OFF if off else NOW_ON)[lang])


async def on_off_button(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = "kz" if context.user_data.get("lang") == "kz" else "ru"
    context.user_data["news_off"] = True
    await query.message.reply_text(NOW_OFF[lang])


async def test_to_admin(update, context: ContextTypes.DEFAULT_TYPE, countdown_fn) -> None:
    """/newstest — администратору: показать, как выглядят сообщения понедельника и пятницы (только ему)."""
    lang = context.user_data.get("lang", "ru")
    week = datetime.now(profiles.ALMATY_TZ).isocalendar()[1]
    for wd in (MON, FRI):
        text, kb = build(lang, wd, countdown_fn(lang), week)
        await update.message.reply_text(text, reply_markup=kb, parse_mode="HTML")
