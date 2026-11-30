# «Сравнить»: 2–4 варианта рядом — вуз, город, порог гранта и запас по баллу, цена, язык, срок, предметы ЕНТ, общежитие.
# Два входа: «Мои 4 выбора» (программы) и карточка группы в «Проверить вуз» (этот вуз против других с той же группой).
# Telegram не умеет таблицы, поэтому каждый вариант — свой блок с одинаковым порядком строк, внизу — итог «что лучше по пунктам».
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup

import choices
import grants
import sitebtn
import universities
import vuzcheck
from formatting import b, esc

NUM = ("1️⃣", "2️⃣", "3️⃣", "4️⃣")
MAX_GROUP_ITEMS = 3


def _short(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def _item_from_program(key: str, who: dict, lang: str) -> dict:
    slug, code = key.split(":")
    p = universities.program(key)
    g = p.get("grant_2026")
    gop = g["gop"].split()[0] if g else None
    st = choices.status(key, who["score"], who["quotas"], who["city"])
    return {"slug": slug, "gop": gop, "st": st, "title": universities.prog_name(p, lang),
            "price": universities.price_text(p, lang) if p.get("open", True) else None,
            "price_kzt": p.get("price_kzt"), "lang_study": universities.languages_text(p, lang) or None,
            "duration": universities.duration_text(p, lang) or None,
            "ent": p.get("ent_subjects") or None}


def _item_from_group(slug: str, gop: str, who: dict, lang: str) -> dict:
    progs = [universities.program(k) for k in vuzcheck.groups_of(slug).get(gop, {}).get("programs", [])]
    prices = sorted(p["price_kzt"] for p in progs if p.get("price_kzt"))
    price = None
    if prices:
        price = (universities.money(prices[0]) if prices[0] == prices[-1]
                 else f"{universities.money(prices[0])} – {universities.money(prices[-1])}") + (" жылына" if lang == "kz" else " в год")
    tokens = []   # языки обучения всех программ группы без повторов, в порядке появления
    for p in progs:
        for tok in (p.get("languages") or "").split(","):
            tok = tok.strip().lower()
            if tok and tok not in tokens:
                tokens.append(tok)
    langs = [("оқу тілі: " + ", ".join(universities._LANGS_KZ.get(t, t) for t in tokens)) if lang == "kz"
             else ("язык обучения: " + ", ".join(tokens))] if tokens else []
    durs = sorted({universities.duration_text(p, lang) for p in progs if universities.duration_text(p, lang)})
    ents = sorted({p["ent_subjects"] for p in progs if p.get("ent_subjects")})
    return {"slug": slug, "gop": gop, "st": choices.status_gop(slug, gop, who["score"], who["quotas"], who["city"]),
            "title": f"{gop} {grants.gop_name(gop)}" + ((f" · бағдарлама: {len(progs)}" if lang == "kz" else f" · программ: {len(progs)}") if len(progs) > 1 else ""),
            "price": price, "price_kzt": prices[0] if prices else None,
            "lang_study": langs[0] if langs else None, "duration": "; ".join(durs[:2]) or None,
            "ent": "; ".join(ents[:2]) or None}


def _block(i: int, it: dict, lang: str) -> list[str]:
    kz = lang == "kz"
    u = universities.UNIS[it["slug"]]
    st = it["st"]
    lines = [f"{NUM[i]} {b(u['short'])} · {esc(u['city'])}", f"   🎓 {esc(_short(it['title'], 80))}"]
    lines.append(f"   🎯 {st['icon']} {choices.tail_text(st, lang)}")
    lines.append("   💳 " + esc(it["price"] or ("баға нақтыланады" if kz else "цена уточняется")))
    meta = " · ".join(x for x in (it["lang_study"], ("⏳ " + it["duration"]) if it["duration"] else None) if x)
    if meta:
        lines.append("   🗣 " + esc(meta))
    if it["ent"]:
        lines.append(("   📝 ҰБТ: " if kz else "   📝 ЕНТ: ") + esc(_short(it["ent"], 70)))
    dorm = u.get("dorm")
    lines.append("   🛏 " + esc(_short(dorm, 90)) if dorm else "   🛏 " + ("жатақхана туралы деректер жоқ" if kz else "общежитие: данных нет"))
    return lines


def _summary(items: list[dict], lang: str) -> list[str]:
    """Итог: у кого ниже порог, больше запас, больше грантов, ниже цена (только если данных у двух и больше)."""
    kz = lang == "kz"

    def pick(vals: dict, low: bool):
        pairs = [(k, v) for k, v in vals.items() if v is not None]
        if len(pairs) < 2:
            return None
        best = (min if low else max)(pairs, key=lambda kv: kv[1])
        # ничья не награждается
        return best[0] if sum(1 for _, v in pairs if v == best[1]) == 1 else None

    name = lambda i: universities.UNIS[items[i]["slug"]]["short"]
    out = []
    easy = pick({i: it["st"].get("min") for i, it in enumerate(items) if it["st"]["kind"] not in ("nodata", "closed")}, True)
    margin = pick({i: it["st"].get("margin", -it["st"].get("gap", 0)) if it["st"]["kind"] in ("ok", "edge", "gap") else None
                   for i, it in enumerate(items)}, False)
    many = pick({i: it["st"].get("count") for i, it in enumerate(items) if it["st"]["kind"] not in ("nodata", "closed")}, False)
    cheap = pick({i: it["price_kzt"] for i, it in enumerate(items)}, True)
    if easy is not None:
        out.append(("🎯 Грантқа ең төмен шек: " if kz else "🎯 Ниже порог гранта: ") + b(name(easy)))
    if margin is not None:
        out.append(("🛡 Ең үлкен қор: " if kz else "🛡 Больше запас по твоему баллу: ") + b(name(margin)))
    if many is not None:
        out.append(("🎓 Грант көбірек: " if kz else "🎓 Больше грантов: ") + b(name(many)))
    if cheap is not None:
        out.append(("💳 Ақылы оқу арзанырақ: " if kz else "💳 Платное дешевле: ") + b(name(cheap)))
    return out


def render(items: list[dict], score: int | None, lang: str) -> str:
    kz = lang == "kz"
    head = "⚖️ " + b("Салыстыру" if kz else "Сравнение") + (f" · {'балл' if kz else 'твой балл'}: {b(score)}" if score is not None else "")
    lines = [head, ""]
    for i, it in enumerate(items):
        lines += _block(i, it, lang) + [""]
    summ = _summary(items, lang)
    if summ:
        lines += ["🏆 " + b("Қорытынды:" if kz else "Итог по пунктам:")] + summ + [""]
    if score is None:
        lines.append("ℹ️ " + ("Баллыңызды жазсаңыз, қорын есептеймін («🎯 Грантқа мүмкіндік»)." if kz
                              else "Скажи свой балл («🎯 Шанс на грант») — посчитаю запас по каждому варианту."))
    lines.append("ℹ️ " + ("2026 жылғы нәтиже бойынша бағалау, кепілдік емес. Бағаны ЖОО сайтынан тексеріңіз." if kz
                          else "Оценка по итогам грантов 2026 года, не гарантия. Цены и условия проверяй на сайте вуза."))
    return "\n".join(lines)


def screen_choices(user_id: int, ud: dict, lang: str):
    """Сравнение всех программ из «Моих 4 выборов»."""
    who = vuzcheck.me(user_id, ud)
    keys = choices.load(user_id, ud)
    items = [_item_from_program(k, who, lang) for k in keys]
    rows = [[Btn("↩️ " + ("Менің 4 таңдауым" if lang == "kz" else "Мои 4 выбора"), callback_data="cz:show:0")]]
    if len(items) < 2:
        text = ("⚖️ " + ("Салыстыру үшін кемінде 2 бағдарлама қосыңыз." if lang == "kz"
                         else "Для сравнения добавь хотя бы 2 программы в «Мои 4 выбора»."))
        return text, InlineKeyboardMarkup(rows)
    if site := sitebtn.row(lang):
        rows.append(site)
    return render(items, who["score"], lang), InlineKeyboardMarkup(rows)


def others_for(slug: str, gop: str, who: dict) -> list[str]:
    """С кем сравнить этот вуз по группе: вузы города человека, потом с наибольшим числом грантов."""
    cand = []
    for s in universities.UNIS:
        if s == slug or not vuzcheck.has_grants(s) or gop not in vuzcheck.groups_of(s):
            continue
        st = choices.status_gop(s, gop, who["score"], who["quotas"], who["city"])
        if st["kind"] in ("nodata", "closed"):
            continue
        cand.append((universities.uni_region(s) != who["home"] if who["home"] else False, -(st.get("count") or 0), s))
    return [s for *_, s in sorted(cand)[:MAX_GROUP_ITEMS - 1]]


def screen_group(slug: str, gop: str, user_id: int, ud: dict, lang: str):
    """Этот вуз и ещё до двух вузов с той же группой — рядом."""
    who = vuzcheck.me(user_id, ud)
    slugs = [slug] + others_for(slug, gop, who)
    items = [_item_from_group(s, gop, who, lang) for s in slugs]
    rows = [[Btn(f"🏛 {universities.UNIS[s]['short']}"[:40], callback_data=f"vz:g:{s}:{gop}")] for s in slugs[1:]]
    rows.append([Btn("↩️ " + ("Топқа оралу" if lang == "kz" else "К карточке группы"), callback_data=f"vz:g:{slug}:{gop}"),
                 Btn(choices.btn("open", lang), callback_data="cz:show:0")])
    if len(items) < 2:
        text = "⚖️ " + ("Салыстыруға басқа ЖОО табылмады." if lang == "kz" else "Для сравнения не нашлось других вузов с этой группой.")
        return text, InlineKeyboardMarkup(rows)
    if site := sitebtn.row(lang):
        rows.append(site)
    return render(items, who["score"], lang), InlineKeyboardMarkup(rows)
