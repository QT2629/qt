# Режим «Проверить вуз»: выбираешь город → вуз → видишь все его группы программ с порогами грантов 2026 и 2025
# и своим запасом в баллах, а по нажатию на группу — подробную карточку (все конкурсы: общий, твои квоты, целевые).
# Данные те же, что у калькулятора (knowledge/catalog/grants.json.gz); статус считает choices.status_gop.
import functools
import re

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import BadRequest

import choices
import grants
import profiles
import sitebtn
import universities
from formatting import b, esc

PAGE_CITIES = 12   # кнопок городов
PAGE_UNIS = 8      # вузов на странице списка
PAGE_GROUPS = 8    # групп на странице обзора вуза
ORDER = {"ok": 0, "edge": 1, "thin": 2, "gap": 3, "noscore": 4, "noscore_user": 4, "nodata": 5, "closed": 5}


# ---------------------------------------------------------------------------
# Данные
# ---------------------------------------------------------------------------
def has_grants(slug: str) -> bool:
    return slug in universities.UNIS and any(grants.uni(slug, gop) for gop in grants.DATA["unis"].get(slug, {}))


@functools.lru_cache(maxsize=None)
def groups_of(slug: str) -> dict:
    """{код группы: {'ent': {предметы ЕНТ программ вуза}, 'programs': [ключи программ]}} — по программам вуза
    и по спискам грантов (если группа есть только в списках, предметы неизвестны)."""
    out: dict[str, dict] = {}
    for code, p in universities.UNIS[slug]["programs"].items():
        g = p.get("grant_2026")
        if g:
            item = out.setdefault(g["gop"].split()[0], {"ent": set(), "programs": []})
            item["ent"].update(p.get("ent_groups") or [])
            item["programs"].append(f"{slug}:{code}")
    for gop in grants.DATA["unis"].get(slug, {}):
        if any((grants.uni(slug, gop).get(y) or {}) for y in grants.YEARS):
            out.setdefault(gop, {"ent": set(), "programs": []})
    return out


def city_label(region: str | None) -> str:
    return universities.REGION_NAMES.get(region, region or "")


def cities() -> list[tuple[str, int]]:
    """Города, где есть вузы с грантами: (регион, число вузов) — сначала самые большие."""
    count: dict[str, int] = {}
    for slug in universities.UNIS:
        r = universities.uni_region(slug)
        if r and has_grants(slug):
            count[r] = count.get(r, 0) + 1
    return sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))


def unis_in(region: str, home: str | None = None) -> list[str]:
    slugs = [s for s in universities.UNIS if has_grants(s) and (region == "all" or universities.uni_region(s) == region)]
    return universities.ordered(slugs, home)


def group_name(gop: str) -> str:
    name = grants.gop_name(gop)
    return f"{gop} {name}".strip()


def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


# ---------------------------------------------------------------------------
# Состояние человека
# ---------------------------------------------------------------------------
def me(user_id: int, ud: dict) -> dict:
    p = profiles.get(user_id) or {}
    return {"score": choices.current_score(user_id, ud), "quotas": grants.parse(p.get("quota")), "city": p.get("city"),
            "pair": ud.get("last_group") or p.get("ent_group"), "home": universities.region_of(p.get("city"))}


def _quota_hint(quotas: list[str], lang: str) -> str:
    kz = lang == "kz"
    if quotas:
        names = ", ".join(grants.label(q, lang).replace("квота: ", "") for q in quotas)
        return ("🎟 " + (f"Ескерілген квоталар: {esc(names)}." if kz else f"Учтены твои квоты: {esc(names)}."))
    return "🎟 " + ("Квота белгіленбеген — «👤 Менің профилім» бөлімінде белгілесеңіз, мүмкіндік артуы мүмкін." if kz
                   else "Квоты не отмечены — отметь их в «👤 Мой профиль», шансы могут вырасти.")


# ---------------------------------------------------------------------------
# Экраны
# ---------------------------------------------------------------------------
def screen_cities(lang: str):
    kz = lang == "kz"
    cs = cities()
    rows = [[Btn("🌐 " + ("Барлық қалалар" if kz else "Все города"), callback_data="vz:l:all:0")]]
    btns = [Btn(f"{city_label(r)} · {n}", callback_data=f"vz:l:{r}:0") for r, n in cs[:PAGE_CITIES * 2]]
    rows += [btns[i:i + 2] for i in range(0, len(btns), 2)]
    text = ("🏛 " + b("ЖОО тексеру" if kz else "Проверить вуз") + "\n\n" +
            ("Қаланы, содан кейін ЖОО-ны таңдаңыз — барлық топтар бойынша 2026 жылғы грант шектерін және өз қорыңызды көрсетемін."
             if kz else
             "Выбери город, затем вуз — покажу по всем группам программ пороги грантов 2026 года и твой запас в баллах."))
    return text, InlineKeyboardMarkup(rows)


def screen_list(region: str, page: int, lang: str, home: str | None):
    kz = lang == "kz"
    slugs = unis_in(region, home)
    chunk = slugs[page * PAGE_UNIS:(page + 1) * PAGE_UNIS]
    rows = [[Btn(f"{universities.UNIS[s]['short']} · {universities.UNIS[s]['city']}"[:60], callback_data=f"vz:o:{s}:0:x")]
            for s in chunk]
    nav = []
    if page > 0:
        nav.append(Btn("⬅️", callback_data=f"vz:l:{region}:{page - 1}"))
    if (page + 1) * PAGE_UNIS < len(slugs):
        nav.append(Btn("➡️", callback_data=f"vz:l:{region}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([Btn("↩️ " + ("Қалалар" if kz else "К городам"), callback_data="vz:start")])
    title = city_label(region) if region != "all" else ("Барлық қалалар" if kz else "Все города")
    text = (f"🏛 {b(title)} — " + (f"{len(slugs)} ЖОО" if kz else f"вузов: {len(slugs)}") + "\n" +
            ("Грант деректері бар ЖОО-ны таңдаңыз:" if kz else "Выбери вуз (только те, где в 2026 были гранты):"))
    return text, InlineKeyboardMarkup(rows)


def _entries(slug: str, st_args: dict, flt: str):
    """[(gop, статус)] групп вуза, отсортированные: сначала где хватает, потом где почти хватает."""
    out = []
    for gop, info in groups_of(slug).items():
        if flt == "m" and st_args["pair"] and info["ent"] and st_args["pair"] not in info["ent"]:
            continue
        st = choices.status_gop(slug, gop, st_args["score"], st_args["quotas"], st_args["city"])
        out.append((gop, st))

    def key(item):
        gop, st = item
        k = st["kind"]
        if k == "ok":
            return (0, -(st["min"] or 0), gop)
        if k == "edge":
            return (1, st["margin"], gop)
        if k == "gap":
            return (3, st["gap"], gop)
        return (ORDER.get(k, 4), 0, gop)
    return sorted(out, key=key)


def screen_overview(slug: str, page: int, flt: str, user_id: int, ud: dict, lang: str):
    """Все группы вуза со статусом по баллу человека. flt: m — только для его предметов ЕНТ, a — все, x — по умолчанию."""
    kz = lang == "kz"
    who = me(user_id, ud)
    if flt == "x":
        flt = "m" if who["pair"] else "a"
    entries = _entries(slug, who, flt)
    shown = [(g, s) for g, s in entries if s["kind"] != "nodata"]
    empty = len(entries) - len(shown)
    u = universities.UNIS[slug]
    score = who["score"]
    head = f"🏛 {b(universities.uni_name(slug, lang))} · {esc(u['city'])}"
    if score is not None:
        head += "\n" + (f"Балл: {b(score)}" if kz else f"Твой балл: {b(score)}")
    lines = [head]
    if flt == "m" and who["pair"]:
        lines.append("📝 " + (f"{esc(universities.ENT_LABELS[who['pair']][lang])} пәндеріне сәйкес топтар" if kz
                              else f"Группы для твоих предметов: {esc(universities.ENT_LABELS[who['pair']][lang])}"))
    lines.append("")
    chunk = shown[page * PAGE_GROUPS:(page + 1) * PAGE_GROUPS]
    for gop, st in chunk:
        lines.append(f"{st['icon']} {b(gop)} {esc(grants.gop_name(gop))}\n    {choices.tail_text(st, lang)}")
    if not chunk:
        lines.append("Грант деректері табылмады." if kz else "Данных о грантах по этим группам нет.")
    if empty:
        lines.append("\n⚪ " + (f"2026 жылы грант берілмеген топтар: {empty}" if kz else f"Групп без грантов в 2026: {empty}"))
    if score is None:
        lines.append("\nℹ️ " + ("Баллыңызды жазсаңыз, әр топқа статус қоямын." if kz
                               else "Напиши балл ЕНТ — поставлю статус каждой группе."))
    lines.append("\n" + _quota_hint(who["quotas"], lang))
    lines.append("ℹ️ " + ("2026 жылғы нәтиже бойынша бағалау, кепілдік емес. Топтың ішіндегі бағдарламаны ЖОО өзі таңдайды." if kz
                          else "Оценка по итогам 2026 года, не гарантия. Грант дают на группу, программу внутри группы уточняй в вузе."))
    lines.append("✅ — " + ("қормен" if kz else "с запасом") + " · 🟠 — " + ("шекте / грант аз" if kz else "на границе / грантов мало")
                 + " · 🟡 — " + ("жетпейді" if kz else "не хватает"))
    rows = [[Btn(f"{st['icon']} {group_name(gop)}"[:56], callback_data=f"vz:g:{slug}:{gop}")] for gop, st in chunk]
    nav = []
    if page > 0:
        nav.append(Btn("⬅️", callback_data=f"vz:o:{slug}:{page - 1}:{flt}"))
    if (page + 1) * PAGE_GROUPS < len(shown):
        nav.append(Btn(f"{page + 1}/{(len(shown) + PAGE_GROUPS - 1) // PAGE_GROUPS} ➡️", callback_data=f"vz:o:{slug}:{page + 1}:{flt}"))
    if nav:
        rows.append(nav)
    if who["pair"]:
        rows.append([Btn(("🔎 Барлық топтар" if kz else "🔎 Показать все группы") if flt == "m"
                         else ("🎯 Менің пәндерім ғана" if kz else "🎯 Только для моих предметов"),
                         callback_data=f"vz:o:{slug}:0:{'a' if flt == 'm' else 'm'}")])
    rows.append([Btn("✍️ " + ("Баллды енгізу" if kz else ("Другой балл" if score is not None else "Ввести балл")),
                     callback_data=f"vz:s:{slug}:-")])
    if site := sitebtn.uni_row(lang, slug):
        rows.append(site)
    rows.append([Btn("↩️ " + ("ЖОО тізімі" if kz else "К списку вузов"), callback_data=f"vz:l:{universities.uni_region(slug) or 'all'}:0")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


def _cat_line(cat: str, slug: str, gop: str, score: int | None, lang: str) -> str | None:
    """Одна строка карточки группы: конкурс, порог и число грантов 2026 и 2025, запас."""
    kz = lang == "kz"
    v26, v25 = grants.get(slug, gop, "2026", cat), grants.get(slug, gop, "2025", cat)
    if not v26 and not v25:
        return None
    name = grants.label(cat, lang).replace("квота: ", "")
    icon = "▫️"
    parts = []
    for year, v in (("2026", v26), ("2025", v25)):
        if not v:
            continue
        n = v[0]
        gw = "грант" if kz else universities.grants_word(n)
        if v[1] is None and len(v) > 2:
            parts.append(f"{year}: {n} {gw}, {grants.pct_text(v[2], lang)}")
        elif v[1] is None:
            parts.append(f"{year}: {n} {gw}")
        else:
            parts.append(f"{year}: " + (f"шек {v[1]} ({n} {gw})" if kz else f"порог {v[1]} ({n} {gw})"))
    note = ""
    if v26 and v26[1] is not None:
        if v26[0] < choices.THIN:
            icon, note = "🟠", (" — грант аз, шек кездейсоқ" if kz else " — грантов мало, порог случайный")
        elif score is not None:
            m = score - v26[1]
            icon = "🟡" if m < 0 else "🟠" if m < choices.MARGIN else "✅"
            note = (f" — {-m} балл жетпейді" if kz else f" — не хватает {-m}") if m < 0 else (f" — қоры {m}" if kz else f" — запас {m}")
    elif not v26:
        icon, note = "⚪", (" — 2026 жылы жоқ" if kz else " — в 2026 не было")
    return f"{icon} {b(name)}: " + " · ".join(parts) + note


def screen_detail(slug: str, gop: str, user_id: int, ud: dict, lang: str):
    kz = lang == "kz"
    who = me(user_id, ud)
    score = who["score"]
    u = universities.UNIS[slug]
    st = choices.status_gop(slug, gop, score, who["quotas"], who["city"])
    lines = [f"🏛 {b(universities.uni_name(slug, lang))} · {esc(u['city'])}", f"🎓 {b(group_name(gop))}"]
    if score is not None:
        lines.append(f"{'Балл' if kz else 'Твой балл'}: {b(score)}")
    lines.append("")
    if st["kind"] in ("ok", "edge", "gap", "thin", "noscore", "noscore_user"):
        headline = {"ok": ("С таким баллом грант реален", "Грант алуға болады"),
                    "edge": ("На границе — нужен запасной вариант", "Шекте — қосалқы нұсқа керек"),
                    "gap": ("Пока не хватает", "Әзірге жетпейді"),
                    "thin": ("Грантов мало — порог случайный", "Грант аз — шек кездейсоқ"),
                    "noscore": ("Балл в списке не указан", "Балл тізімде жоқ"),
                    "noscore_user": ("Напиши свой балл", "Баллыңызды жазыңыз")}[st["kind"]][kz]
        lines.append(f"{st['icon']} {b(headline)} — {choices.tail_text(st, lang)}")
    else:
        lines.append(f"{st['icon']} " + choices.tail_text(st, lang))
    lines.append("")
    cats = ["g"] + [c for c in grants.cats_for(who["quotas"], who["city"]) if c != "g"]
    seen = set()
    for c in cats:
        if c in seen:
            continue
        seen.add(c)
        if line := _cat_line(c, slug, gop, score, lang):
            lines.append(line)
    nat26, nat25 = grants.get(None, gop, "2026", "g"), grants.get(None, gop, "2025", "g")
    if nat26 and nat26[1] is not None:
        here = grants.get(slug, gop, "2026", "g")
        extra = ""
        if here and here[1] is not None:
            d = here[1] - nat26[1]
            extra = ((" · бұл ЖОО-да ел бойынша орташадан " + (f"{d} балл жоғары" if d > 0 else f"{-d} балл төмен") if kz else
                      " · в этом вузе " + (f"выше на {d}" if d > 0 else f"ниже на {-d}") + " относительно страны") if d else "")
        lines.append("\n🇰🇿 " + (f"Ел бойынша жалпы конкурс: {nat26[1]}" if kz else f"По стране, общий конкурс: от {nat26[1]}")
                     + (f" (2025: {nat25[1]})" if nat25 and nat25[1] is not None else "") + extra)
    progs = groups_of(slug).get(gop, {}).get("programs", [])
    if progs:
        lines.append("\n📚 " + b("Бағдарламалар:" if kz else "Программы в группе:"))
        for key in progs[:6]:
            lines.append("• " + esc(_short(universities.prog_name(universities.program(key), lang), 80)))
        if len(progs) > 6:
            lines.append(f"…тағы {len(progs) - 6}" if kz else f"…и ещё {len(progs) - 6}")
    if re.fullmatch(r"B0(0\d|1\d|20)", gop):   # педагогические группы B001–B020
        lines.append("\n🎓 " + ("Педагогикалық мамандықтарға ҰБТ-дан кемінде 75 балл, арнайы емтихан («рұқсат») және грант бойынша кемінде 3 жыл жұмыс өтеу керек. Шарттарын қабылдау комиссиясынан нақтылаңыз." if kz
                               else "Педагогика: на ЕНТ не меньше 75 баллов, специальный экзамен («допуск») и отработка не меньше 3 лет по госгранту. Условия уточни в приёмной."))
    lines.append("\n" + _quota_hint(who["quotas"], lang))
    lines.append("ℹ️ " + ("2026 жылғы нәтиже бойынша бағалау, кепілдік емес: келесі жылы шектер өзгереді." if kz
                          else "Оценка по итогам грантов 2026 года, не гарантия: в следующем году границы будут другими."))
    rows = [[Btn(("➕ " + _short(universities.prog_name(universities.program(k), lang), 34))[:48], callback_data=f"cz:add:{k}")]
            for k in progs[:4]]
    rows.append([Btn("⚖️ " + ("Басқа ЖОО-мен салыстыру" if kz else "Сравнить с другими вузами"), callback_data=f"vz:c:{slug}:{gop}")])
    if st["kind"] in ("gap", "thin", "edge"):
        rows.append([Btn("🛟 " + ("Қосалқы нұсқалар" if kz else "Запасные варианты"), callback_data=f"vz:f:{slug}:{gop}")])
    rows.append([Btn("✍️ " + ("Басқа балл" if kz else "Другой балл"), callback_data=f"vz:s:{slug}:{gop}"),
                 Btn(choices.btn("open", lang), callback_data="cz:show:0")])
    if site := sitebtn.uni_row(lang, slug):
        rows.append(site)
    rows.append([Btn("↩️ " + ("Барлық топтар" if kz else "Все группы вуза"), callback_data=f"vz:o:{slug}:0:x")])
    return "\n".join(lines), InlineKeyboardMarkup(rows)


# ---------------------------------------------------------------------------
# Вход из бота
# ---------------------------------------------------------------------------
def ask_score_text(lang: str) -> str:
    return ("Баллыңызды жазыңыз (0-ден 140-қа дейін), мысалы: 112" if lang == "kz"
            else "Напиши свой балл ЕНТ числом от 0 до 140, например: 112")


async def _show(query, context, chat_id: int, text: str, markup) -> None:
    """Меняем текущее сообщение; если не вышло (например, оно слишком старое) — шлём новое."""
    try:
        await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=markup)
    except BadRequest as e:
        if "not modified" in str(e).lower():
            return
        await context.bot.send_message(chat_id, text, parse_mode=ParseMode.HTML, reply_markup=markup)


async def send_start(context, chat_id: int, lang: str) -> None:
    text, markup = screen_cities(lang)
    await context.bot.send_message(chat_id, text, parse_mode=ParseMode.HTML, reply_markup=markup)


async def on_callback(query, context, lang: str, user_id: int, chat_id: int) -> None:
    """Все кнопки «vz:...»: start | l:<город>:<стр> | o:<вуз>:<стр>:<фильтр> | g:<вуз>:<группа> | s:<вуз>:<группа или ->."""
    parts = query.data.split(":")
    kind = parts[1]
    ud = context.user_data
    if kind == "start":
        text, markup = screen_cities(lang)
    elif kind == "l":
        region, page = parts[2], int(parts[3])
        text, markup = screen_list(region, page, lang, universities.region_of((profiles.get(user_id) or {}).get("city")))
    elif kind == "o":
        slug = parts[2]
        if slug not in universities.UNIS:
            return
        text, markup = screen_overview(slug, int(parts[3]), parts[4] if len(parts) > 4 else "x", user_id, ud, lang)
    elif kind == "g":
        slug, gop = parts[2], parts[3]
        if slug not in universities.UNIS:
            return
        text, markup = screen_detail(slug, gop, user_id, ud, lang)
    elif kind == "c":   # сравнение: «ch» — мои 4 выбора, иначе вуз + группа
        import compare
        if parts[2] == "ch":
            text, markup = compare.screen_choices(user_id, ud, lang)
        else:
            if parts[2] not in universities.UNIS:
                return
            text, markup = compare.screen_group(parts[2], parts[3], user_id, ud, lang)
    elif kind == "f":   # запасные варианты по группе
        import fallback
        slug, gop = parts[2], parts[3]
        if slug not in universities.UNIS:
            return
        text, markup = fallback.screen(slug, gop, user_id, ud, lang)
    elif kind == "s":   # ввести другой балл: следующее число в чате — балл
        ud["await_vz"] = {"slug": parts[2], "gop": None if parts[3] == "-" else parts[3]}
        await context.bot.send_message(chat_id, ask_score_text(lang))
        return
    else:
        return
    await _show(query, context, chat_id, text, markup)


async def on_text(update, context, lang: str, text: str) -> bool:
    """Ждём балл после «Другой балл»: True, если сообщение разобрано здесь."""
    state = context.user_data.get("await_vz")
    if not state:
        return False
    m = re.fullmatch(r"\s*(\d{1,3})\s*(балл\w*)?\s*", text or "")
    if not m or not 0 <= int(m.group(1)) <= universities.MAX_ENT_SCORE:
        if re.search(r"\d", text or "") and len(text) < 15:
            await update.message.reply_text(ask_score_text(lang))
            return True
        context.user_data.pop("await_vz", None)   # человек спросил о другом — забываем
        return False
    context.user_data.pop("await_vz")
    score = int(m.group(1))
    context.user_data["last_score"] = score
    uid, chat_id = update.effective_user.id, update.effective_chat.id
    if state["gop"]:
        out = screen_detail(state["slug"], state["gop"], uid, context.user_data, lang)
    else:
        out = screen_overview(state["slug"], 0, "x", uid, context.user_data, lang)
    await context.bot.send_message(chat_id, out[0], parse_mode=ParseMode.HTML, reply_markup=out[1])
    return True
