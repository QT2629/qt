# «Не хватает баллов — что делать»: для выбранной группы программ в вузе показывает запасные пути.
#  1) та же специальность в других вузах, где балла хватает (сначала вуз из города человека);
#  2) другие группы этого же вуза для тех же предметов ЕНТ, где хватает;
#  3) платное обучение: цены программ группы;
#  4) квоты, которые снизили бы порог (если человек имеет на них право);
#  5) сокращённое обучение после колледжа;
#  6) сколько баллов добрать.
# Всё считается по итогам грантов 2026 года; это подсказка, а не гарантия.
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup

import choices
import grants
import sitebtn
import universities
import vuzcheck
from formatting import b, esc

MAX_OTHER_UNIS = 6
MAX_SAME_UNI = 4


def _line(slug: str, gop: str, st: dict, lang: str) -> str:
    u = universities.UNIS[slug]
    return f"{st['icon']} {b(u['short'])} · {esc(u['city'])} — {choices.tail_text(st, lang)}"


def other_unis(slug: str, gop: str, who: dict) -> list[tuple[str, dict]]:
    """Другие вузы с той же группой, где балла хватает (✅ или 🟠): сначала город человека, потом самые сильные."""
    out = []
    for s in universities.UNIS:
        if s == slug or not vuzcheck.has_grants(s) or gop not in vuzcheck.groups_of(s):
            continue
        st = choices.status_gop(s, gop, who["score"], who["quotas"], who["city"])
        if st["kind"] in ("ok", "edge"):
            out.append((s, st))
    out.sort(key=lambda x: (universities.uni_region(x[0]) != who["home"] if who["home"] else False, -(x[1]["min"] or 0)))
    return out[:MAX_OTHER_UNIS]


def same_uni_groups(slug: str, gop: str, who: dict) -> list[tuple[str, dict]]:
    """Другие группы этого вуза с теми же предметами ЕНТ, где хватает с запасом."""
    ent = vuzcheck.groups_of(slug).get(gop, {}).get("ent") or set()
    out = []
    for g, info in vuzcheck.groups_of(slug).items():
        if g == gop or (ent and info["ent"] and not (ent & info["ent"])):
            continue
        st = choices.status_gop(slug, g, who["score"], who["quotas"], who["city"])
        if st["kind"] == "ok":
            out.append((g, st))
    out.sort(key=lambda x: -(x[1]["min"] or 0))
    return out[:MAX_SAME_UNI]


def helping_quotas(slug: str, gop: str, who: dict) -> list[tuple[str, int, int]]:
    """Квоты, которых нет у человека, но по которым в этом вузе порог 2026 не выше его балла: (квота, порог, грантов)."""
    out = []
    if who["score"] is None or "s" in who["quotas"]:
        return out
    for cat in grants.PROFILE_QUOTAS:
        if cat in who["quotas"] or cat in grants.NO_SCORE or cat == "s":
            continue
        v = grants.get(slug, gop, "2026", cat)
        if v and v[1] is not None and v[0] >= choices.THIN and v[1] <= who["score"]:
            out.append((cat, v[1], v[0]))
    return sorted(out, key=lambda x: x[1])


def screen(slug: str, gop: str, user_id: int, ud: dict, lang: str):
    kz = lang == "kz"
    who = vuzcheck.me(user_id, ud)
    score = who["score"]
    u = universities.UNIS[slug]
    st = choices.status_gop(slug, gop, score, who["quotas"], who["city"])
    lines = ["🛟 " + b("Қосалқы нұсқалар" if kz else "Запасные варианты"),
             f"🏛 {b(universities.uni_name(slug, lang))} · 🎓 {b(vuzcheck.group_name(gop))}"]
    if score is None:
        lines += ["", "Баллыңызды жазыңыз — қосалқы нұсқаларды таңдаймын." if kz else
                  "Напиши свой балл ЕНТ — подберу запасные варианты."]
        rows = [[Btn("✍️ " + ("Баллды енгізу" if kz else "Ввести балл"), callback_data=f"vz:s:{slug}:{gop}")]]
        return "\n".join(lines), InlineKeyboardMarkup(rows)
    lines.append(f"{'Балл' if kz else 'Твой балл'}: {b(score)} · {st['icon']} {choices.tail_text(st, lang)}")
    lines.append("")
    found = False

    others = other_unis(slug, gop, who)
    if others:
        found = True
        lines.append("🏛 " + b("Сол мамандық, басқа ЖОО-лар, балл жететін жерде:" if kz else "Та же специальность, другие вузы, где хватает:"))
        lines += [_line(s, gop, st2, lang) for s, st2 in others]
        lines.append("")

    same = same_uni_groups(slug, gop, who)
    if same:
        found = True
        lines.append("🔁 " + b("Осы ЖОО-дағы басқа топтар (сол пәндер), балл жететін:" if kz else "Другие группы этого вуза для тех же предметов, где хватает:"))
        lines += [f"{st2['icon']} {b(g)} {esc(grants.gop_name(g))} — {choices.tail_text(st2, lang)}" for g, st2 in same]
        lines.append("")

    qs = helping_quotas(slug, gop, who) if st["kind"] in ("gap", "thin", "edge") else []
    if qs:
        found = True
        lines.append("🎟 " + b("Егер квотаға құқығыңыз болса, шек төмен:" if kz else "Если у тебя есть право на квоту, порог ниже:"))
        for cat, mn, n in qs:
            name = grants.label(cat, lang).replace("квота: ", "")
            lines.append(f"• {esc(name)} — " + (f"шек {mn} ({n} грант)" if kz else f"порог {mn} ({n} {universities.grants_word(n)})"))
        lines.append("   " + ("Квотаны құжатпен растау керек, оны «👤 Менің профилім» бөлімінде белгілеңіз." if kz
                              else "Квоту нужно подтвердить документами; отметь её в «👤 Мой профиль» — и расчёт учтёт."))
        lines.append("")

    if "s" not in who["quotas"]:
        v = grants.get(slug, gop, "2026", "s")
        if v and v[1] is not None and v[0] >= choices.THIN and (st["kind"] != "ok"):
            found = True
            lines.append("🎓 " + (f"Колледжден кейін қысқартылған оқу: шек {v[1]} ({v[0]} грант)." if kz
                                 else f"После колледжа (сокращённое обучение): порог {v[1]} ({v[0]} {universities.grants_word(v[0])})."))
            lines.append("")

    progs = vuzcheck.groups_of(slug).get(gop, {}).get("programs", [])
    priced = [(k, universities.program(k)) for k in progs if universities.program(k).get("price_kzt")]
    if priced:
        found = True
        lines.append("💳 " + b("Ақылы оқу (грант болмаса):" if kz else "Платное обучение, если грант не получится:"))
        for k, p in priced[:3]:
            lines.append("• " + esc(universities.prog_name(p, lang)[:60]) + " — " + esc(universities.price_text(p, lang)))
        lines.append("   " + ("Бағаны қабылдау комиссиясынан нақтылаңыз." if kz else "Цену уточни в приёмной комиссии."))
        lines.append("")

    if st["kind"] in ("gap", "thin", "edge"):
        need = (st.get("gap") or 0) if st["kind"] == "gap" else None
        if need:
            lines.append("📈 " + (f"Тағы +{need} балл керек. Бейіндік пәндер ең көп балл береді (140-тан 2 × 50): олардан қосыңыз, пробник тапсырып, нәтижені «Менің пробниктерім» бөліміне енгізіңіз." if kz
                                 else f"Нужно ещё +{need} {universities.balls_word(need)}. Профильные предметы дают больше всего баллов (2 × 50 из 140) — добирай на них; "
                                      f"сдай пробник и внеси результат в «Мои пробники»."))
        else:
            lines.append("📈 " + ("Қоры аз — қосалқы ЖОО-лар мен ақылы бөлімді де ұмытпаңыз." if kz
                                 else "Запас небольшой — подай заявления и в запасные вузы, и на платное."))
        lines.append("")
    if not found:
        lines.append("Бұл топ бойынша қосалқы нұсқа табылмады. Баллыңызға сай барлық нұсқаны «🎯 Грантқа мүмкіндік» арқылы қараңыз." if kz else
                     "По этой группе запасных вариантов не нашлось. Посмотри все варианты под свой балл: кнопка «🎯 Шанс на грант».")
    lines.append("ℹ️ " + ("2026 жылғы нәтиже бойынша бағалау, кепілдік емес." if kz else "Оценка по итогам грантов 2026 года, не гарантия."))

    rows = []
    for s, _ in others[:4]:
        rows.append([Btn(f"🏛 {universities.UNIS[s]['short']}"[:40], callback_data=f"vz:g:{s}:{gop}")])
    if not found:
        rows.append([Btn(choices.btn("chance", lang), callback_data="act:chance")])
    rows.append([Btn("↩️ " + ("Топқа оралу" if kz else "К карточке группы"), callback_data=f"vz:g:{slug}:{gop}"),
                 Btn(choices.btn("open", lang), callback_data="cz:show:0")])
    if site := sitebtn.uni_row(lang, slug):
        rows.append(site)
    return "\n".join(lines).strip(), InlineKeyboardMarkup(rows)
