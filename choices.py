# «Мои 4 выбора»: до четырёх программ по приоритету, как при подаче заявления на грант (правила 2026 года).
# Грант получает первый сверху выбор, на который хватает балла. Бот показывает по каждому выбору статус
# (по итогам грантов 2026 года, с учётом квот человека) и честно говорит, чего не хватает.
# Хранение: в базе (profiles.db) — только если у человека есть личная страница (он дал согласие);
# иначе — в памяти разговора, до перезапуска бота.
import grants
import profiles
import sitebtn
import universities
from formatting import b, esc

MAX = 4
MARGIN = universities.GRANT_MARGIN
THIN = 4   # меньше грантов в конкурсе — порог случайный (как в правилах бота: при 1–3 грантах цифре верить нельзя)


# ---------------------------------------------------------------------------
# Хранение
# ---------------------------------------------------------------------------
def load(user_id: int, user_data: dict) -> list[str]:
    if profiles.get(user_id):
        with profiles._connect() as conn:
            rows = conn.execute("SELECT key FROM choices WHERE user_id = ? ORDER BY pos", (user_id,)).fetchall()
        return [r[0] for r in rows if _known(r[0])]
    return [k for k in user_data.get("choices", []) if _known(k)]


def save(user_id: int, user_data: dict, keys: list[str]) -> None:
    keys = keys[:MAX]
    if profiles.get(user_id):
        with profiles._connect() as conn:
            conn.execute("DELETE FROM choices WHERE user_id = ?", (user_id,))
            conn.executemany("INSERT INTO choices (user_id, pos, key) VALUES (?, ?, ?)",
                             [(user_id, i, k) for i, k in enumerate(keys)])
    else:
        user_data["choices"] = keys


def _known(key: str) -> bool:
    slug, _, code = key.partition(":")
    return slug in universities.UNIS and code in universities.UNIS[slug]["programs"]


def add(user_id: int, user_data: dict, key: str) -> str:
    """'ok' | 'dup' | 'full' | 'unknown'."""
    if not _known(key):
        return "unknown"
    keys = load(user_id, user_data)
    if key in keys:
        return "dup"
    if len(keys) >= MAX:
        return "full"
    save(user_id, user_data, keys + [key])
    return "ok"


def remove(user_id: int, user_data: dict, i: int) -> None:
    keys = load(user_id, user_data)
    if 0 <= i < len(keys):
        del keys[i]
        save(user_id, user_data, keys)


def move_up(user_id: int, user_data: dict, i: int) -> None:
    keys = load(user_id, user_data)
    if 0 < i < len(keys):
        keys[i - 1], keys[i] = keys[i], keys[i - 1]
        save(user_id, user_data, keys)


def current_score(user_id: int, user_data: dict) -> int | None:
    """Балл для расчёта: последний, который человек называл калькулятору, иначе последний из его результатов."""
    if user_data.get("last_score") is not None:
        return user_data["last_score"]
    rows = profiles.scores(user_id)
    if not rows:
        return None
    real = [r for r in rows if r.get("kind") == "ent"]
    return (real or rows)[-1]["total"]


# ---------------------------------------------------------------------------
# Расчёт статуса одного выбора
# ---------------------------------------------------------------------------
def status(key: str, score: int | None, quotas: list[str], city: str | None) -> dict:
    """Статус одной программы (см. status_gop). Если набора на программу нет или грантов по ней нет — тоже сказано."""
    slug, code = key.split(":")
    p = universities.program(key)
    if not p.get("open", True):
        return {"icon": "⛔", "kind": "closed"}
    g = p.get("grant_2026")
    if not g:
        return {"icon": "⚪", "kind": "nodata"}
    return status_gop(slug, g["gop"].split()[0], score, quotas, city)


def status_gop(slug: str, gop: str, score: int | None, quotas: list[str], city: str | None) -> dict:
    """Статус вуза по группе программ (код ГОП, например B057), по итогам грантов 2026 года:
    {'icon', 'kind': ok|edge|gap|thin|nodata|noscore|noscore_user, 'min', 'gap'/'margin', 'count', 'cat', 'min_2025'}.
    Берём конкурс с самым низким порогом из доступных человеку (общий, его квоты, целевые), но только если в нём
    не меньше THIN грантов: при 1–3 грантах порог случайный."""
    cats = grants.cats_for(quotas, city)
    solid = grants.best(slug, gop, "2026", [c for c in cats if (v := grants.get(slug, gop, "2026", c)) and v[0] >= THIN])
    best = solid or grants.best(slug, gop, "2026", cats)
    if not best:
        return {"icon": "⚪", "kind": "nodata"}
    cat, n, mn = best
    if not solid and mn is not None:   # грантов мало, порог случайный — уверенную галочку не ставим
        return {"icon": "🟠", "kind": "thin", "cat": cat, "count": n, "min": mn, "min_2025": None, "gop": gop}
    out = {"cat": cat, "count": n, "min": mn, "gop": gop}
    prev = grants.get(slug, gop, "2025", cat)
    out["min_2025"] = prev[1] if prev and prev[1] is not None else None
    if mn is None:
        return {**out, "icon": "ℹ️", "kind": "noscore"}
    if score is None:
        return {**out, "icon": "▫️", "kind": "noscore_user"}
    margin = score - mn
    if margin < 0:
        return {**out, "icon": "🟡", "kind": "gap", "gap": -margin}
    if margin < MARGIN:
        return {**out, "icon": "🟠", "kind": "edge", "margin": margin}
    return {**out, "icon": "✅", "kind": "ok", "margin": margin}


def tail_text(st: dict, lang: str) -> str:
    """Подпись к статусу: «порог 100, запас 12 (2025: 99) · 1006 грантов · сельская квота»."""
    kz = lang == "kz"
    k = st["kind"]
    quota = ""
    if st.get("cat") and st["cat"] not in ("g",):
        quota = " · " + esc(grants.label(st["cat"], lang).replace("квота: ", ""))
    if k == "closed":
        tail = "2026 жылы қабылдау жоқ" if kz else "в 2026 году набора нет"
    elif k == "nodata":
        tail = ("2026 жылы бұл ЖОО-ға грант берілмеген" if kz else "в 2026 году грантов в этот вуз по этой группе не было")
    elif k in ("noscore", "noscore_user"):
        if st.get("min") is None:
            tail = "грант бар, бірақ тізімде балл көрсетілмеген" if kz else "грант был, но балл в списке не указан"
        else:
            tail = (f"өткен жылғы шек — {st['min']} балл" if kz else f"порог прошлого года — {st['min']}")
    elif k == "thin":
        tail = (f"грант аз ({st['count']}), шек {st['min']} кездейсоқ болуы мүмкін" if kz
                else f"грантов мало ({st['count']}), порог {st['min']} может быть случайным")
    elif k == "gap":
        tail = (f"шек {st['min']}, {st['gap']} балл жетпейді" if kz else f"порог {st['min']}, не хватает {st['gap']}")
    elif k == "edge":
        tail = (f"шек {st['min']}, қоры тек {st['margin']} балл" if kz else f"порог {st['min']}, запас всего {st['margin']}")
    else:
        tail = (f"шек {st['min']}, қоры {st['margin']} балл" if kz else f"порог {st['min']}, запас {st['margin']}")
    prev = ""
    if st.get("min_2025") is not None and st.get("min") is not None:
        prev = f" (2025: {st['min_2025']})"
    cnt = ""
    if st.get("count") and k not in ("closed", "nodata", "thin"):
        cnt = f" · {st['count']} " + ("грант" if kz else universities.grants_word(st["count"]))
    return f"{tail}{prev}{cnt}{quota}"


def _line(i: int, key: str, st: dict, lang: str) -> str:
    slug, code = key.split(":")
    p = universities.program(key)
    name = universities.prog_name(p, lang)
    name = name if len(name) <= 70 else name[:67].rstrip() + "…"
    head = f"{i + 1}. {st['icon']} {b(universities.uni_name(slug, lang))} — {esc(name)}"
    return f"{head}\n    {tail_text(st, lang)}"


# ---------------------------------------------------------------------------
# Текст «Мои 4 выбора»
# ---------------------------------------------------------------------------
def view(keys: list[str], score: int | None, quotas: list[str], city: str | None, lang: str) -> str:
    kz = lang == "kz"
    if not keys:
        return ("📋 " + b("Менің 4 таңдауым" if kz else "Мои 4 выбора") + "\n\n" +
                ("Грантқа өтініш бергенде 4 ЖОО мен 4 бағдарламаға дейін көрсетуге болады. Грантты сіз өтетін ең бірінші таңдау алады — "
                 "сондықтан армандағыңызды жоғарыға, сенімдісін төменге қойған дұрыс.\n\n"
                 "Қосу үшін: «Вузы и цены» → ЖОО → бағдарлама, карточкада «➕ Менің 4 таңдауыма» батырмасын басыңыз."
                 if kz else
                 "При подаче на грант можно указать до 4 вузов и 4 программ. Грант получает первый сверху выбор, "
                 "на который хватает балла — поэтому мечту ставь выше, а надёжный вариант ниже.\n\n"
                 "Как добавить: «Вузы и цены» → вуз → программа, на карточке нажми «➕ В мои 4 выбора»."))
    sts = [status(k, score, quotas, city) for k in keys]
    lines = ["📋 " + b("Менің 4 таңдауым" if kz else "Мои 4 выбора") + (f" · {b(score)} " + ("балл" if kz else universities.balls_word(score)) if score is not None else ""), ""]
    lines += [_line(i, k, st, lang) for i, (k, st) in enumerate(zip(keys, sts))]
    lines.append("")
    if score is None:
        lines.append("ℹ️ " + ("Баллыңызды білсем, әр таңдауға статус қоямын: «🎯 Грантқа мүмкіндік» арқылы жазыңыз."
                              if kz else "Скажи балл — поставлю статус каждому выбору: нажми «🎯 Шанс на грант» и напиши балл."))
    else:
        first = next((i for i, st in enumerate(sts) if st["kind"] in ("ok", "edge")), None)
        if first is not None:
            lines.append("🎯 " + (f"Грант №{first + 1} таңдауға түседі (өткен жылғы шек бойынша)." if kz
                                else f"Грант по прошлогодним порогам пойдёт на выбор №{first + 1}."))
        else:
            near = min((st["gap"] for st in sts if st["kind"] == "gap"), default=None)
            lines.append("⚠️ " + ((f"Өткен жылғы шекпен бірде-бір таңдауға жетпейді. Ең жақыны — тағы +{near} балл." if near is not None
                                  else "Өткен жылғы шекпен бірде-бір таңдауға жетпейді.") if kz else
                                 (f"По порогам прошлого года ни на один выбор не хватает. Ближайший — ещё +{near} {universities.balls_word(near)}."
                                  if near is not None else "По порогам прошлого года ни на один выбор не проходишь.")))
        if not any(st["kind"] == "ok" for st in sts):
            lines.append("🛟 " + ("Сенімді қосалқы нұсқа жоқ — қоры мол бағдарламаны қосыңыз немесе ақылы бөлімді қарастырыңыз." if kz
                                else "Надёжного запасного нет: добавь вариант с хорошим запасом или держи в уме платное."))
        elif sts[-1]["kind"] != "ok" and len(keys) == MAX:
            lines.append("🛟 " + ("Соңғы таңдауды ең сенімдісі етіп қойыңыз." if kz else "Последним выбором лучше поставить самый надёжный."))
    if len(keys) < MAX:
        n = MAX - len(keys)
        lines.append("➕ " + (f"Тағы {n} таңдау қосуға болады." if kz else f"Можно добавить ещё: {n}."))
    lines.append("\nℹ️ " + ("Бұл 2026 жылғы нәтиже бойынша бағалау, кепілдік емес: келесі жылы шектер өзгереді. Квотаны құжатпен растау керек." if kz
                            else "Это оценка по итогам грантов 2026 года, а не гарантия: в этом году границы будут другими. Квоту нужно подтвердить документами."))
    lines.append("✅ — " + ("қормен" if kz else "с запасом") + " · 🟠 — " + ("шекте" if kz else "на границе") + " · 🟡 — "
                 + ("жетпейді" if kz else "не хватает") + " · ⚪ — " + ("грант жоқ" if kz else "грантов не было"))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Кнопки (для bot.py)
# ---------------------------------------------------------------------------
BTN = {
    "add": ("➕ В мои 4 выбора", "➕ Менің 4 таңдауыма"),
    "open": ("📋 Мои 4 выбора", "📋 Менің 4 таңдауым"),
    "chance": ("🎯 Шанс на грант", "🎯 Грантқа мүмкіндік"),
    "added": ("✅ Добавлено в «Мои 4 выбора»", "✅ «Менің 4 таңдауыма» қосылды"),
    "dup": ("Эта программа уже в списке.", "Бұл бағдарлама тізімде бар."),
    "full": ("Уже 4 выбора — убери один в «📋 Мои 4 выбора».", "4 таңдау бар — «📋 Менің 4 таңдауым» бөлімінде біреуін алып тастаңыз."),
}


def btn(name: str, lang: str) -> str:
    return BTN[name][lang == "kz"]


def first_gap(keys: list[str], score: int | None, quotas: list[str], city: str | None) -> tuple[str, str] | None:
    """Первый выбор, на который не хватает (или едва хватает) балла: (вуз, группа) — для кнопки «Запасные варианты»."""
    if score is None:
        return None
    for k in keys:
        st = status(k, score, quotas, city)
        if st["kind"] in ("gap", "thin", "edge") and st.get("gop"):
            return k.split(":")[0], st["gop"]
    return None


def keyboard(keys: list[str], lang: str, fallback: tuple[str, str] | None = None):
    from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup
    rows = []
    for i, k in enumerate(keys):
        slug = k.split(":")[0]
        name = universities.UNIS[slug]["short"]
        row = [Btn(f"❌ {i + 1}. {name}"[:40], callback_data=f"cz:del:{i}")]
        if i > 0:
            row.insert(0, Btn(f"⬆️ {i + 1}", callback_data=f"cz:up:{i}"))
        rows.append(row)
    if len(keys) >= 2:
        rows.append([Btn("⚖️ " + ("Салыстыру" if lang == "kz" else "Сравнить"), callback_data="vz:c:ch")])
    if fallback:
        rows.append([Btn("🛟 " + ("Қосалқы нұсқалар" if lang == "kz" else "Запасные варианты"),
                         callback_data=f"vz:f:{fallback[0]}:{fallback[1]}")])
    rows.append([Btn(btn("chance", lang), callback_data="act:chance")])
    if site := sitebtn.row(lang):
        rows.append(site)
    return InlineKeyboardMarkup(rows)
