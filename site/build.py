#!/usr/bin/env python3
"""Сборка статического сайта Pro4U: python site/build.py [--base /pro4u] [--out site/dist]"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
for k in ("TELEGRAM_BOT_TOKEN", "ANTHROPIC_API_KEY"):
    os.environ.setdefault(k, "build")
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp(prefix="pro4u_site_"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

import universities as U  # noqa: E402
import grants  # noqa: E402
from templates import (fav_button, esc, text, paras, ul, plural, fmt_date, fmt_price, trunc, ext_link, tg_button,  # noqa: E402
                       crumbs, important, page, clean, is_agg, icon, TG_PROFILE, TG_CHANCE)

WARNINGS: list[str] = []
GOP_RE = re.compile(r"^[A-Z]\d{3}\b")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


def warn(msg):
    WARNINGS.append(msg)


def pid(code: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", code).lower()


def gop_of(p: dict) -> str:
    g = (p.get("grant_2026") or {}).get("gop") or ""
    if g:
        return g.split()[0]
    sec = p.get("section") or ""
    return sec[:4] if GOP_RE.match(sec) else ""


_SEC_NAMES: dict[str, str] = {}


def gop_name(gop: str) -> str:
    """Название группы: из файла грантов, а если там нет — из поля section программ («B086 Медицина» -> «Медицина»)."""
    if not gop:
        return ""
    n = grants.gop_name(gop)
    if n:
        return n
    if not _SEC_NAMES:
        for u in U.UNIS.values():
            for p in u["programs"].values():
                sec = (p.get("section") or "").strip()
                if GOP_RE.match(sec) and sec[4:].strip():
                    _SEC_NAMES.setdefault(sec[:4], sec[4:].strip())
        _SEC_NAMES["_"] = ""
    return _SEC_NAMES.get(gop, "")


# Предметы ЕНТ в данных записаны по-разному («Математика + География» и «География + Математика», «Математика и Информатика»,
# с приписками «Уточняйте в приёмной комиссии»). Для фильтра и страниц приводим пару к одному виду — как в боте (ENT_LABELS),
# иначе один и тот же набор предметов дробится на несколько пунктов, и вузы «пропадают» при выборе одного из них.
_SUBJECTS = {
    "математика": "Математика", "физика": "Физика", "информатика": "Информатика", "география": "География",
    "биология": "Биология", "химия": "Химия", "всемирная история": "Всемирная история", "основы права": "Основы права",
    "иностранный язык": "Иностранный язык", "английский язык": "Иностранный язык", "иностранный (английский) язык": "Иностранный язык",
    "казахский язык": "Казахский язык", "казахская литература": "Казахская литература",
    "русский язык": "Русский язык", "русская литература": "Русская литература",
}
_NOTE_TAIL = re.compile(r"(\.\s*Уточняйте в приёмной комиссии\.?|\s*\((?:ЕНТ, граждане РК|английский или немецкий|для лиц по ст\. 39[^)]*)\))\s*$")
_CREATIVE = re.compile(r"^Творческий экзамен(\s*\+\s*Творческий экзамен|\s*\(два экзамена\))?$")
_PAIR_CANON: dict[frozenset, str] = {}


def canon_ent(e: str) -> str:
    """Пара предметов в виде из ENT_LABELS; всё непонятное (списки «или», внутренние экзамены вуза) остаётся как есть."""
    if not _PAIR_CANON:
        for lab in U.ENT_LABELS.values():
            ru = lab["ru"]
            if " + " in ru and "/" not in ru:
                _PAIR_CANON[frozenset(ru.split(" + "))] = ru
    s = _NOTE_TAIL.sub("", e.strip()).strip()
    if _CREATIVE.match(s):
        return "Творческий экзамен"
    if re.fullmatch(r"Казахский/Русский язык и Казахская/Русская литература|Казахский/русский язык \+ литература", s):
        return "Казахский/русский язык + литература"
    parts = [x.strip().lower() for x in re.split(r"\s*\+\s*|\s+и\s+", s)]
    if len(parts) == 2 and all(x in _SUBJECTS for x in parts):
        return _PAIR_CANON.get(frozenset(_SUBJECTS[x] for x in parts), e)
    return e


def ent_of(p: dict) -> str:
    e = p.get("ent_subjects") or ""
    return "" if is_agg(e) else canon_ent(e)


def open_programs(u: dict) -> list[dict]:
    return sorted((p for p in u["programs"].values() if p.get("open")), key=lambda p: (p["name_ru"].casefold(), p["code"]))


def score_text(v) -> str:
    if v[1] is not None:
        return str(v[1])
    if len(v) > 2 and v[2] is not None:
        return grants.pct_text(v[2], "ru")  # «от 46,4% от максимального балла» — как в боте
    return "балл в списке не указан"


def grants_table(data: dict, year: str, caption: str) -> str:
    cats = (data or {}).get(year) or {}
    rows = sorted(((c, v) for c, v in cats.items() if v and v[0]), key=lambda x: (-x[1][0], grants.label(x[0])))
    if not rows:
        return f"<h4>{esc(caption)}</h4><p class='muted'>В списках {esc(year)} года данных нет.</p>"
    body = "".join(f"<tr><td>{esc(grants.label(c))}</td><td class='num'>{v[0]}</td><td>{esc(score_text(v))}</td></tr>"
                   for c, v in rows)
    return (f"<h4>{esc(caption)}</h4><div class='tbl'><table><thead><tr><th>Категория</th><th>Грантов</th>"
            f"<th>Мин. балл</th></tr></thead><tbody>{body}</tbody></table></div>")


GRANT_CAPTION = ("<p class='small muted'>Мин. балл — самый низкий балл среди получивших грант, "
                 "не официальный порог.</p>")


def country_block(gop: str) -> str:
    c = grants.country(gop)
    rows = []
    for year in ("2026", "2025"):
        for cat, name in (("g", "Общий конкурс"), ("r", "Сельская квота")):
            v = (c.get(year) or {}).get(cat)
            if v and v[0]:
                rows.append(f"<tr><td>{esc(name)}</td><td>{year}</td><td class='num'>{v[0]}</td>"
                            f"<td>{esc(score_text(v))}</td></tr>")
    if not rows:
        return ""
    return ("<h4>По стране (все вузы)</h4><div class='tbl'><table><thead><tr><th>Конкурс</th><th>Год</th>"
            "<th>Грантов</th><th>Мин. балл</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def dl(rows) -> str:
    rows = [(k, v) for k, v in rows if v]
    def ico(k):
        kl = k.lower()
        for key, i in (("город", "📍"), ("тип", "🏛"), ("сайт", "🌐"), ("приёмн", "📞"), ("програм", "📋"), ("цен", "💰"), ("стоим", "💰"),
                       ("срок", "📅"), ("язык", "🗣"), ("общеж", "🏠"), ("грант", "🎓"), ("балл", "🎯"), ("ент", "📝")):
            if key in kl:
                return i + " "
        return ""
    return "<dl class='facts'>" + "".join(f"<dt>{ico(k)}{esc(k)}</dt><dd>{v}</dd>" for k, v in rows) + "</dl>" if rows else ""


def uni_titles(u: dict) -> str:
    h = f"<h1>{esc(u['short'])}</h1>"
    name = u["name_ru"]
    sub = f"<p class='lead'>{esc(name)}"
    kz = u.get("name_kz")
    if kz and kz != name and kz != u["short"]:
        sub += f"<br><span class='muted'>{esc(kz)}</span>"
    return h + sub + "</p>"


def contacts_html(u: dict) -> str:
    a = u.get("admissions") or {}
    parts = []
    if a.get("phones"):
        parts.append("Телефон: " + ", ".join(text(p) for p in a["phones"]))
    em = (a.get("email") or "").strip()
    if em:
        parts.append("Эл. почта: " + (f'<a href="mailto:{esc(em)}">{esc(em)}</a>' if EMAIL_RE.match(em) else text(em)))
    if a.get("address"):
        parts.append("Адрес: " + text(a["address"]))
    if a.get("hours"):
        parts.append("Часы работы: " + text(a["hours"]))
    if a.get("url"):
        parts.append("Страница приёмной комиссии: " + ext_link(a["url"]))
    return "<br>".join(parts)


def special_block(u: dict) -> str:
    s = u.get("admission_special")
    if not s:
        return ""
    out = ["<section class='card'><h2>Особый порядок поступления</h2>"]
    if s.get("summary"):
        out.append(paras(s["summary"]))
    rows = []
    if s.get("exam_name"):
        rows.append(("Экзамен", text(s["exam_name"])))
    if s.get("ent_required") is not None and s.get("ent_required") != "":
        v = s["ent_required"]
        word = ("да" if v else "нет") if isinstance(v, bool) else str(v)
        rows.append(("Нужен ли ЕНТ", text(word) + (" — " + text(s["ent_note"]) if s.get("ent_note") else "")))
    elif s.get("ent_note"):
        rows.append(("ЕНТ", text(s["ent_note"])))
    for key, label in (("eligibility", "Кто может поступать"), ("deadlines", "Сроки"), ("grants", "Гранты"),
                       ("diploma", "Диплом")):
        if s.get(key):
            rows.append((label, text(s[key])))
    if s.get("documents"):
        rows.append(("Документы", ul(s["documents"])))
    out.append(dl(rows))
    out.append("</section>")
    return "".join(out)


def uni_page(base: str, u: dict, progs: list[dict]) -> str:
    slug = u["slug"]
    n = len(progs)
    checked = (u.get("admission_special") or {}).get("checked_on") or u.get("checked_on")
    desc = (f"{u['short']}: программы, гранты, поступление. {u['city']}, "
            f"{n} {plural(n, 'программа', 'программы', 'программ')} бакалавриата.")
    facts = dl([
        ("Город", text(u["city"] + (f", {u['region']}" if u.get("region") and u["region"] != u["city"] else ""))),
        ("Тип", text(u.get("type"))),
        ("Официальный сайт", ext_link(u["website"]) if u.get("website") else ""),
        ("Приёмная комиссия", contacts_html(u)),
        ("Список программ на сайте вуза", ext_link(u["programs_url"]) if u.get("programs_url") else ""),
    ])
    body = [crumbs(base, [(u["short"], None)]), uni_titles(u), fav_button("university", slug),
            f"<section class='card'>{facts}</section>", important(checked)]
    if u.get("notes"):
        body.append(f"<section class='card'><h2>О вузе</h2>{paras(u['notes'])}</section>")
    body.append(special_block(u))
    if u.get("price_note"):
        body.append(f"<section class='card'><h2>Стоимость</h2>{paras(u['price_note'])}</section>")
    if u.get("dorm"):
        body.append(f"<section class='card'><h2>Общежитие</h2>{paras(u['dorm'])}</section>")
    # программы по группам
    groups: dict[str, list[dict]] = {}
    for p in progs:
        groups.setdefault(p.get("section") or "Без группы", []).append(p)
    body.append(f"<section><h2>Программы бакалавриата ({n})</h2>")
    if not progs:
        body.append("<p class='muted'>Открытых программ в справке нет — уточняйте в приёмной комиссии.</p>")
    for sec in sorted(groups, key=str.casefold):
        body.append(f"<details class='grp' open><summary>{esc(sec)} <span class='muted'>({len(groups[sec])})</span></summary><ul class='plist'>")
        for p in groups[sec]:
            tag = " <span class='badge'>набор уточняйте</span>" if p.get("not_in_reference") else ""
            body.append(f"<li><a href=\"{esc(base)}/vuz/{esc(slug)}/{pid(p['code'])}/\">{esc(p['name_ru'])}</a> "
                        f"<span class='muted'>{esc(p['code'])}</span>{tag}</li>")
        body.append("</ul></details>")
    body.append("</section>")
    # гранты по группам
    rows = []
    seen = {}
    for p in progs:
        g = gop_of(p)
        if g and g not in seen:
            seen[g] = p
    for g in sorted(seen):
        v = (grants.uni(slug, g).get("2026") or {}).get("g")
        if v and v[0]:
            rows.append(f"<tr><td>{esc(g)} {esc(gop_name(g))}</td><td class='num'>{v[0]}</td>"
                        f"<td>{esc(score_text(v))}</td></tr>")
    if rows:
        body.append("<section class='card'><h2>Гранты по группам 2026</h2><p class='small muted'>Общий конкурс "
                    "в этом вузе.</p><div class='tbl'><table><thead><tr><th>Группа программ</th><th>Грантов</th>"
                    "<th>Мин. балл</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
                    + GRANT_CAPTION + "</section>")
    body.append(f"<p>{tg_button(ctx='u_' + slug)}</p>")
    return page(base, f"{u['short']}: программы, гранты, поступление", desc, "\n".join(b for b in body if b))


def program_page(base: str, u: dict, p: dict) -> str:
    slug = u["slug"]
    gop = gop_of(p)
    gname = gop_name(gop)
    ent = ent_of(p)
    desc = (f"{p['name_ru']} — {u['short']}. Предметы ЕНТ: {ent or 'уточняйте'}. "
            f"Группа: {(gop + ' ' + gname).strip() if gop else (p.get('section') or '—')}.")
    checked = (u.get("admission_special") or {}).get("checked_on") or u.get("checked_on")
    uni_url = f"{base}/vuz/{slug}/"
    body = [crumbs(base, [(u["short"], uni_url), (p["name_ru"], None)]),
            f"<h1>{esc(p['name_ru'])}</h1><p class='lead'><a href=\"{esc(uni_url)}\">{esc(u['name_ru'])}</a>, "
            f"{esc(u['city'])}</p>", fav_button("program", f"{slug}/{pid(p['code'])}")]
    if p.get("not_in_reference"):
        body.append("<p class='card warn'>Программа есть в реестре, но нет в справке вуза — набор уточняйте "
                    "в приёмной.</p>")
    price = (fmt_price(p["price_kzt"]) if p.get("price_kzt")
             else ("цена не указана — уточняйте в приёмной"))
    if p.get("price_other"):
        price += f" ({clean(p['price_other'])})"
    rows = [("Код программы", esc(p["code"])),
            ("Группа программ", esc(((gop + " " + gname).strip()) if gop else (p.get("section") or ""))),
            ("Предметы ЕНТ", text(ent) + (f"<br><span class='muted'>{text(p['ent_note'])}</span>" if p.get("ent_note") else "")),
            ("Срок обучения", text(p.get("duration"))), ("Язык обучения", text(p.get("languages"))),
            ("Формат", text(p.get("format"))),
            ("Стоимость", text(price)),
            ("Страница на сайте вуза", ext_link(p["url"]) if p.get("url") else "")]
    body.append(f"<section class='card'>{dl(rows)}</section>")
    body.append(important(checked))
    for key, title in (("about", "О программе"),):
        if p.get(key):
            body.append(f"<section class='card'><h2>{title}</h2>{paras(p[key])}</section>")
    for key, title in (("tracks", "Траектории"), ("key_courses", "Ключевые дисциплины"),
                       ("careers", "Кем работать"), ("workplaces", "Где работать"),
                       ("outcomes", "Результаты обучения")):
        v = p.get(key)
        if isinstance(v, str):
            v = [v]
        if v:
            body.append(f"<section class='card'><h2>{title}</h2>{ul(v)}</section>")
    # гранты
    if gop:
        ug = grants.uni(slug, gop)
        cn = grants.country(gop)
        if ug or cn:
            g = [f"<section class='card'><h2>Гранты по группе {esc(gop)}" + (f" «{esc(gname)}»" if gname else "")
                 + "</h2><p class='small muted'>Гранты даются на группу программ, а не на отдельную программу.</p>"]
            g.append(grants_table(ug, "2026", f"2026, в этом вузе ({u['short']})"))
            g.append(grants_table(ug, "2025", f"2025, в этом вузе ({u['short']})"))
            g.append(country_block(gop))
            g.append(GRANT_CAPTION + "</section>")
            body.append("".join(g))
    body.append(f"<p>{tg_button(ctx='p_' + slug + '_' + pid(p['code']))}</p>")
    return page(base, f"{p['name_ru']} — {u['short']}", desc, "\n".join(b for b in body if b))


_RU_LAT = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяқұүңөәіһ", ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "kh", "ts", "ch", "sh", "sh", "", "y", "", "e", "yu", "ya", "q", "u", "u", "n", "o", "a", "i", "h"]))
_LAT_RU = {"a": "а", "b": "б", "c": "с", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х", "i": "и", "j": "ж", "k": "к", "l": "л",
           "m": "м", "n": "н", "o": "о", "p": "п", "q": "к", "r": "р", "s": "с", "t": "т", "u": "у", "v": "в", "w": "в", "x": "кс",
           "y": "й", "z": "з"}


def _translit(word: str) -> str:
    """Латиница ↔ кириллица по звучанию: «КБТУ» находится и по «kbtu», «AITU» — по «аиту»."""
    low = word.lower()
    if re.search(r"[а-яёәғқңөұүһі]", low):
        return "".join(_RU_LAT.get(ch, ch) for ch in low)
    return "".join(_LAT_RU.get(ch, ch) for ch in low)


def alt_names(u: dict) -> list[str]:
    """Другие названия вуза для поиска: сокращения, прежние названия, перевод и транслитерация."""
    names = {a.lower() for a in (u.get("aliases") or []) if a}
    try:
        names |= {ab.lower() for ab, _caps, _slug in U._abbr_list(u["slug"], u) if len(ab) >= 3}
    except Exception:  # нет таблицы сокращений — ищем по остальным названиям
        pass
    for k in ("name_kz", "name_en"):
        if u.get(k):
            names.add(str(u[k]).lower())
    for n in list(names):
        if len(n) <= 40:
            names.add(_translit(n))
    names -= {(u.get("short") or "").lower(), (u.get("name_ru") or "").lower(), ""}
    return sorted(names)[:40]


MONTHS_RU = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()


def ent_schedule() -> dict:
    """График ЕНТ из knowledge/ent_schedule.json (тот же файл, по которому бот шлёт напоминания)."""
    return json.loads((ROOT / "knowledge" / "ent_schedule.json").read_text(encoding="utf-8"))


def day_month(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS_RU[int(m) - 1]}"


def date_range(a: str | None, b: str | None) -> str:
    if not a:
        return ""
    if not b:
        return "с " + day_month(a)
    if a[:7] == b[:7]:
        return f"{int(a[8:])}–{day_month(b)}"
    return f"{day_month(a)} – {day_month(b)}"


def next_registration(sch: dict, today: date) -> dict | None:
    """Ближайшая подача заявления на ЕНТ на дату сборки (на странице пересчитывает home.js по сегодняшней дате)."""
    best = None
    for key in ("jan", "mar", "main"):
        s = sch["sessions"][key]
        end = date.fromisoformat(s["reg_end"] or s["reg_start"])
        if end < today:
            continue
        if best is None or s["reg_start"] < best["reg_start"]:
            best = s
    return best


def sessions_json(sch: dict) -> str:
    rows = [{"name": s["name_ru"], "reg_start": s["reg_start"], "reg_end": s["reg_end"]}
            for s in (sch["sessions"][k] for k in ("jan", "mar", "main"))]
    return esc(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))


def sessions_table(sch: dict) -> str:
    rows = ""
    for key in ("jan", "mar", "main"):
        s = sch["sessions"][key]
        rows += (f"<tr><td><b>{esc(s['name_ru'])}</b><br><span class='muted small'>{esc(s['purpose_ru'])}</span></td>"
                 f"<td>{date_range(s['reg_start'], s['reg_end'])}</td><td>{date_range(s['test_start'], s['test_end'])}</td></tr>")
    return ("<div class='tbl'><table><thead><tr><th>Сессия</th><th>Заявления</th><th>Тестирование</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


def path_card(base: str, sch: dict) -> str:
    """«Твой путь к вузу»: шанс на грант (считает бот), ближайший срок ЕНТ, сохранённые вузы, профиль."""
    b = esc(base)
    nxt = next_registration(sch, date.today())
    dl_value = day_month(nxt["reg_start"])[:6].rstrip() if nxt else "—"
    return f"""<section class="card path" aria-labelledby="path-h"><h2 id="path-h">Твой путь к вузу</h2>
<div class="path-stats">
<a class="stat tg-ask" href="{TG_CHANCE}" rel="noopener"><span class="label">Шанс на грант</span><span class="value accent">Посчитать</span><span class="hint">итоги 2026</span></a>
<a class="stat" href="{b}/sroki/"><span class="label">Дедлайн ЕНТ</span><span class="value" id="dl-stat">{esc(dl_value)}</span><span class="hint" id="dl-stat-hint">заявления</span></a>
<a class="stat" href="{b}/profil/"><span class="label">Сохранено</span><span class="value" id="fav-count">—</span><span class="hint" id="fav-hint">вузов</span></a>
</div>
<a class="btn btn-block tg-ask" href="{TG_PROFILE}" rel="noopener">{icon("user", "sm")}Мой профиль</a>
</section>"""


def deadline_card(base: str, sch: dict) -> str:
    """Блок «Ближайший срок»: дата подачи заявления на ЕНТ и сколько дней осталось (дни считает home.js)."""
    nxt = next_registration(sch, date.today())
    if not nxt:
        return ""
    title = f"{nxt['name_ru']}: приём заявлений"
    approx = "" if sch.get("confirmed") else "<div class='small muted'>Даты ориентировочные</div>"
    return f"""<section class="card deadline" id="deadline" data-sessions="{sessions_json(sch)}">
<div class="dl-ico">{icon("calendar")}</div>
<div class="dl-body"><div class="dl-title" id="dl-title">{esc(title)}</div>
<div class="small muted"><span id="dl-range">{esc(date_range(nxt['reg_start'], nxt['reg_end']))}</span><span class="days" id="dl-days"></span></div>{approx}</div>
<a class="more-link" href="{esc(base)}/sroki/">Подробнее</a>
</section>"""


def home_page(base: str, unis: list[dict], n_prog: int) -> str:
    sch = ent_schedule()
    items = "".join(
        f"<li><a href=\"{esc(base)}/vuz/{esc(u['slug'])}/\">{esc(u['short'])}</a> <span class='muted'>"
        f"{esc(u['city'])} · {len(open_programs(u))}</span></li>" for u in unis)
    body = (path_card(base, sch)
            + '<div id="search-root"></div>'
            + deadline_card(base, sch)
            + '<div id="search-results"></div>'
            + f"<section id='static-list'><h2>Все вузы по алфавиту ({len(unis)})</h2><ul class='ulist'>{items}</ul></section>")
    head = (f'<link rel="stylesheet" href="{esc(base)}/static/search.css">\n')
    end = (f'<script src="{esc(base)}/static/search.js" defer></script>\n'
           f'<script src="{esc(base)}/static/home.js" defer></script>\n')
    return page(base, "Pro4U — навигатор по вузам для абитуриентов",
                "Навигатор по вузам для абитуриентов Казахстана: программы, цены, гранты, правила приёма.",
                body, head_extra=head, body_end=end, active="home")


def sroki_page(base: str) -> str:
    """Уведомления: сроки ЕНТ (тот же график, по которому бот присылает напоминания) и как включить напоминания."""
    sch = ent_schedule()
    body = [crumbs(base, [("Сроки ЕНТ", None)]), "<h1>Сроки ЕНТ и напоминания</h1>",
            f"<section class='card'><h2>Когда подавать заявление и сдавать</h2>{sessions_table(sch)}"
            f"<p class='small muted'>{esc(sch['note_ru'])}</p></section>",
            "<section class='card'><h2>Напоминания</h2><p>Бот напомнит в Telegram о регистрации и тестировании: "
            "за неделю, за день и в день срока. Напоминания включаются на странице профиля в боте.</p>"
            f"<p><a class='btn tg-ask' href='{TG_PROFILE}' rel='noopener'>Открыть профиль в боте</a></p></section>",
            important()]
    return page(base, "Сроки ЕНТ: когда подавать заявление — Pro4U",
                "Сроки ЕНТ: январская, мартовская и основная (грантовая) сессии — даты приёма заявлений и тестирования.",
                "\n".join(body), active="notif")


def special_page(base: str, unis: list[dict]) -> str:
    sp = [u for u in unis if u.get("admission_special")]
    items = []
    for u in sp:
        s = u["admission_special"]
        sm = trunc(clean(s.get("summary") or ""), 220)
        items.append(f"<li class='card'><a href=\"{esc(base)}/vuz/{esc(u['slug'])}/\"><strong>{esc(u['short'])}</strong></a> "
                     f"<span class='muted'>{esc(u['city'])}</span><br>{esc(sm)}</li>")
    body = [crumbs(base, [("Особый приём", None)]), "<h1>Особый порядок поступления</h1>",
            "<p class='lead'>Вузы, где приём идёт не только по ЕНТ или со своими экзаменами и условиями. "
            f"Всего: {len(sp)}. Список по алфавиту.</p>", important(), "<ul class='cards'>" + "".join(items) + "</ul>",
            f"<p>{tg_button()}</p>"]
    return page(base, "Особый порядок поступления в вузы Казахстана",
                f"{len(sp)} вузов с собственными экзаменами и особыми условиями приёма: список по алфавиту.", "\n".join(body),
                active="special")


def about_page(base: str, n_u: int, n_p: int) -> str:
    body = f"""{crumbs(base, [("О проекте", None)])}
<h1>О проекте</h1>
<section class="card"><h2>Что это</h2>
<p>Pro4U — независимый справочник для абитуриентов Казахстана и одноимённый Telegram-бот. На сайте собраны {n_u} вузов
и {n_p} программ бакалавриата: предметы ЕНТ, описание программ, стоимость, правила приёма и госгранты.</p></section>
<section class="card"><h2>О данных</h2>
<p>Для каждого вуза указана дата проверки, если она известна. Ссылки на сайте ведут только на официальные сайты вузов.</p></section>
<section class="card"><h2>Уточняйте в приёмной</h2>
<p>Правила приёма меняются каждый год. Сроки, цены, документы и проходные баллы обязательно проверяйте в приёмной
комиссии вуза. «Мин. балл» по грантам — самый низкий балл среди получивших грант в прошлых списках, а не официальный
порог и не прогноз.</p></section>
<section class="card"><h2>Независимость</h2>
<p>Проект ведёт автор бота, а не университет. Все вузы показаны на равных и по алфавиту: без рейтингов, оценок и
рекомендаций «лучший — худший». Решение остаётся за вами и вашей семьёй.</p></section>
<section class="card"><h2>Бот в Telegram</h2>
<p>Бот поможет подобрать специальность, посчитать шансы на грант и напомнит о сроках ЕНТ.</p><p>{tg_button()}</p></section>"""
    return page(base, "О проекте Pro4U", "Pro4U — независимый справочник по вузам Казахстана: откуда данные, "
                "почему важно уточнять в приёмной, как мы относимся ко всем вузам одинаково.", body, active="about")


def profile_page(base: str) -> str:
    """Профиль: «Мой ЕНТ» (дата и время, обратный отсчёт; хранится в браузере) и избранное (подгружает auth.js)."""
    sch = ent_schedule()
    sessions = {k: {"name": v["name_ru"], "ts": v["test_start"], "te": v["test_end"]} for k, v in sch["sessions"].items()}
    body = (crumbs(base, [("Профиль", None)]) + "<h1>Профиль</h1>"
            "<section class='card'><h2>Мой ЕНТ</h2>"
            "<p class='small muted'>Введите дату и смену тестирования из билета ЕНТ (09:00 или 14:00). Сайт покажет, сколько осталось, а бот напомнит лично вам: за неделю, за 3 дня, за день и за 2 часа до начала.</p>"
            "<div class='ent-form'><label>Дата ЕНТ<input type='date' id='ent-date'></label>"
            "<label>Время начала<select id='ent-time'><option value='09:00'>09:00 (утро)</option><option value='14:00'>14:00 (день)</option></select></label>"
            "<label>Пункт тестирования (по желанию)<input type='text' id='ent-place' maxlength='80' placeholder='Город, адрес, аудитория'></label>"
            "<button class='btn' id='ent-save' type='button'>Сохранить</button>"
            "<button class='btn btn-ghost' id='ent-clear' type='button'>Удалить</button></div>"
            "<div id='ent-out' hidden><div class='ent-count'><div><b id='c-d'>0</b><span>дней</span></div>"
            "<div><b id='c-h'>0</b><span>часов</span></div><div><b id='c-m'>0</b><span>минут</span></div></div>"
            "<p id='ent-line'></p><p id='ent-msg' class='ent-msg' hidden></p>"
            f"<p><a class='btn tg-ask' id='ent-tg' href='#' rel='noopener' data-tg='{TG_PROFILE.replace('start=go_profile', 'start=ent_')}'>🔔 Напомнить в Telegram</a> <a class='btn btn-ghost' id='ent-ics' href='#'>Добавить в календарь</a></p>"
            f"<p class='small'><a href='{esc(base)}/sroki/'>Все сроки ЕНТ</a></p></section>"
            "<section class='card'><h2>Избранное</h2>"
            f'<div id="fav-root" data-base="{esc(base)}">'
            '<p id="fav-status" class="muted">Загрузка…</p><ul id="fav-list" class="plist"></ul>'
            '<div id="fav-guest" class="note" hidden><p>Избранное доступно, когда сайт открыт из Telegram-бота: '
            'так сайт узнаёт вас без пароля. Откройте бота и нажмите кнопку «🌐 Сайт» рядом с полем ввода.</p>'
            f"<p>{tg_button()}</p></div></div></section>"
            "<section class='card'><h2>Напоминания и шанс на грант</h2><p class='small muted'>Напоминания о регистрации и тестировании, "
            "расчёт шанса на грант и ваши настройки находятся в профиле бота.</p>"
            f"<p><a class='btn tg-ask' href='{TG_PROFILE}' rel='noopener'>Открыть профиль в боте</a></p></section>"
            f"<script>window.ENT_SESSIONS={json.dumps(sessions, ensure_ascii=False)};</script>")
    end = f'<script src="{esc(base)}/static/myent.js" defer></script>\n'
    return page(base, "Профиль — Pro4U", "Ваш профиль: дата и время ЕНТ с обратным отсчётом и избранные вузы и программы.",
                body, body_end=end, active="fav")


def redirect_page(base: str) -> str:
    url = f"{base}/profil/"
    return (f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Профиль — Pro4U</title><meta name="description" content="Профиль: ваш ЕНТ и избранное.">'
            f'<meta http-equiv="refresh" content="0; url={esc(url)}"><link rel="canonical" href="{esc(url)}">'
            f'<script>location.replace({json.dumps(url)});</script></head>'
            f'<body><p><a href="{esc(url)}">Перейти в профиль</a></p></body></html>')


def write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="")
    ap.add_argument("--out", default=str(HERE / "dist"))
    a = ap.parse_args()
    base = a.base.rstrip("/")
    out = Path(a.out)
    t0 = time.time()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    unis = sorted(U.UNIS.values(), key=lambda u: (u["short"].casefold(), u["slug"]))
    count = 0
    index = []
    n_prog = 0
    no_ent: list[str] = []
    for u in unis:
        progs = open_programs(u)
        n_prog += len(progs)
    write(out / "index.html", home_page(base, unis, n_prog)); count += 1
    for u in unis:
        progs = open_programs(u)
        write(out / "vuz" / u["slug"] / "index.html", uni_page(base, u, progs)); count += 1
        seen = {}
        entry = {"slug": u["slug"], "short": u["short"], "name": u["name_ru"], "city": u["city"],
                 "type": u.get("type") or "", "special": bool(u.get("admission_special")), "alt": alt_names(u),
                 "url": f"vuz/{u['slug']}/", "programs": []}
        for p in progs:
            k = pid(p["code"])
            if k in seen:
                warn(f"{u['slug']}: pid {k} повторяется ({seen[k]} / {p['code']})")
                continue
            seen[k] = p["code"]
            write(out / "vuz" / u["slug"] / k / "index.html", program_page(base, u, p)); count += 1
            gop = gop_of(p)
            entry["programs"].append({"name": p["name_ru"], "code": p["code"], "url": f"vuz/{u['slug']}/{k}/",
                                      "ent": ent_of(p), "gop": gop,
                                      "gop_name": gop_name(gop),
                                      "price": p.get("price_kzt") or None})
            if not ent_of(p):
                no_ent.append(f"{u['slug']}:{p['code']}")
        index.append(entry)
    if no_ent:
        warn(f"{len(no_ent)} программ без ent_subjects (у вузов-филиалов; строка ЕНТ скрыта), например {no_ent[:3]}")
    write(out / "osobyi-priem" / "index.html", special_page(base, unis)); count += 1
    write(out / "o-proekte" / "index.html", about_page(base, len(unis), n_prog)); count += 1
    write(out / "profil" / "index.html", profile_page(base)); count += 1
    write(out / "moe" / "index.html", redirect_page(base)); count += 1  # старый адрес (бот открывает /moe/)
    write(out / "sroki" / "index.html", sroki_page(base)); count += 1
    write(out / "data" / "index.json",
          json.dumps({"generated": date.today().isoformat(), "unis": index}, ensure_ascii=False, separators=(",", ":")))
    st = HERE / "static"
    if st.exists():
        shutil.copytree(st, out / "static")
    for need in ("style.css", "search.js", "search.css", "home.js"):
        if not (out / "static" / need).exists():
            warn(f"нет static/{need}")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"Страниц HTML: {count} (вузов {len(unis)}, программ {n_prog}); размер {size/1e6:.1f} МБ; "
          f"индекс {(out/'data'/'index.json').stat().st_size/1e6:.2f} МБ; {time.time()-t0:.1f} с; "
          f"предупреждений: {len(WARNINGS)}")
    for w in WARNINGS[:50]:
        print("  warning:", w)


if __name__ == "__main__":
    main()
