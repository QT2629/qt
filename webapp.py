# Telegram Mini App: веб-интерфейс Pro4U (поиск вузов, шанс на грант, сроки ЕНТ, профиль).
# Работает в том же процессе, что и бот: небольшой веб-сервер aiohttp отдаёт страницу из папки miniapp/ и JSON-API.
# Данные — те же, что у бота (universities.py, grants, profiles.db, ent_schedule.json); ничего нового не выдумываем.
# «Избранное» хранится в облаке Telegram (CloudStorage) на стороне пользователя — в нашу базу оно не попадает.
import hashlib
import hmac
import json
import logging
import re
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qsl

from aiohttp import web

import config
import grants
import profile_bot
import profiles
import universities as U
from texts import t as bot_t

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).parent / "miniapp"
PAGE_SIZE = 20
INIT_DATA_MAX_AGE = 7 * 24 * 3600  # Mini App может быть открыт долго — подпись Telegram считаем годной неделю

# ---------------------------------------------------------------------------
# Популярные направления: по коду группы ГОП (как в списках грантов) и по словам в названии программы.
# ---------------------------------------------------------------------------
def _codes(*items: str) -> set[str]:
    out = set()
    for item in items:
        if "-" in item:
            a, b = item.split("-")
            out |= {f"B{n:03d}" for n in range(int(a[1:]), int(b[1:]) + 1)}
        else:
            out.add(item)
    return out


DIRECTIONS = {
    "it": {"ru": "IT", "kz": "IT", "codes": _codes("B057-B059", "B157", "B158"),
           "words": r"информацион|программн|компьютер|кибер|software|data science|искусственн"},
    "med": {"ru": "Медицина", "kz": "Медицина", "codes": _codes("B094"),
            "words": r"медицин|стоматолог|фармац|сестрин|педиатр|лечебн|здравоохран", "not": r"инженер|техни|\bit\b"},
    "law": {"ru": "Право", "kz": "Құқық", "codes": _codes("B049", "B145"), "words": r"юриспруд|\bправо\b|правоохран"},
    "design": {"ru": "Дизайн", "kz": "Дизайн", "codes": _codes("B031"), "words": r"дизайн"},
    "business": {"ru": "Бизнес", "kz": "Бизнес", "codes": _codes("B044-B047"),
                 "words": r"менеджмент|маркетинг|финанс|экономик|бизнес|учет и аудит|учёт и аудит"},
    "eng": {"ru": "Инженерия", "kz": "Инженерия", "codes": _codes("B056", "B060-B071", "B074", "B076", "B126", "B162",
                                                                  "B165-B167", "B171-B173", "B183", "B265"),
            "words": r"инженер|инжиниринг|машиностро|строительств|энергетик|автоматизац"},
}
for _d in DIRECTIONS.values():
    _d["re"] = re.compile(_d["words"], re.I)
    _d["not_re"] = re.compile(_d["not"], re.I) if _d.get("not") else None


def _gop_code(p: dict) -> str | None:
    g = p.get("grant_2026") or {}
    return g["gop"].split()[0] if g.get("gop") else None


def in_direction(p: dict, key: str) -> bool:
    d = DIRECTIONS[key]
    if _gop_code(p) in d["codes"]:
        return True
    name = p.get("name_ru", "")
    return bool(d["re"].search(name)) and not (d["not_re"] and d["not_re"].search(name))


def _programs(slug: str, group: str | None, direction: str | None) -> list[dict]:
    progs = list(U.UNIS[slug]["programs"].values())
    if group:
        progs = [p for p in progs if group in p.get("ent_groups", [])]
    if direction in DIRECTIONS:
        progs = [p for p in progs if in_direction(p, direction)]
    return progs


# ---------------------------------------------------------------------------
# Проверка, что запрос пришёл из Telegram (подпись initData), и кто пользователь
# ---------------------------------------------------------------------------
def check_init_data(init_data: str) -> dict | None:
    """Проверяет подпись Telegram (https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)."""
    if not init_data or not config.TELEGRAM_BOT_TOKEN:
        return None
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    got = pairs.pop("hash", "")
    check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", config.TELEGRAM_BOT_TOKEN.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(hmac.new(secret, check.encode(), hashlib.sha256).hexdigest(), got):
        return None
    if time.time() - int(pairs.get("auth_date", "0")) > INIT_DATA_MAX_AGE:
        return None
    try:
        return json.loads(pairs.get("user", "{}")) or None
    except ValueError:
        return None


def _user(request: web.Request) -> dict | None:
    return check_init_data(request.headers.get("X-Telegram-Init-Data", ""))


def _lang(request: web.Request, profile: dict | None = None, user: dict | None = None) -> str:
    q = request.query.get("lang")
    if q in ("ru", "kz"):
        return q
    if profile and profile.get("lang") in ("ru", "kz"):
        return profile["lang"]
    return "kz" if user and str(user.get("language_code", "")).startswith("kk") else "ru"


# ---------------------------------------------------------------------------
# Сроки ЕНТ: ближайшая подача заявления (из knowledge/ent_schedule.json, даты могут быть ориентировочными)
# ---------------------------------------------------------------------------
def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def sessions_info(lang: str) -> list[dict]:
    sch = profiles.schedule()
    kz = lang == "kz"
    out = []
    for key, s in sch["sessions"].items():
        st = profiles.stage(key) or {}
        out.append({"key": key, "name": s["name_kz" if kz else "name_ru"], "purpose": s["purpose_kz" if kz else "purpose_ru"],
                    "reg_start": s["reg_start"], "reg_end": s["reg_end"], "test_start": s["test_start"],
                    "test_end": s["test_end"], "stage": st.get("stage"), "days": st.get("days"),
                    "date": _iso(st.get("date"))})
    return out


def next_deadline(lang: str, sessions: list[str] | None = None) -> dict | None:
    """Ближайшая подача заявления на ЕНТ (по выбранным в профиле ЕНТ, если они есть): дата и сколько дней осталось."""
    today = profiles.today()
    best = None
    for s in sessions_info(lang):
        if sessions and s["key"] not in sessions:
            continue
        rs = date.fromisoformat(s["reg_start"]) if s["reg_start"] else None
        re_ = date.fromisoformat(s["reg_end"]) if s["reg_end"] else None
        if re_ and re_ < today or (not re_ and rs and rs < today):
            continue
        if rs and today < rs:
            item = {"kind": "reg_start", "date": rs.isoformat(), "days": (rs - today).days}
        elif re_:
            item = {"kind": "reg_end", "date": re_.isoformat(), "days": (re_ - today).days}
        else:
            continue
        item.update(session=s["name"], reg_start=s["reg_start"], reg_end=s["reg_end"], purpose=s["purpose"])
        if best is None or item["date"] < best["date"]:
            best = item
    if best is None and sessions:  # по выбранным ЕНТ всё прошло — покажем общий ближайший срок
        return next_deadline(lang)
    if best:
        best["confirmed"] = bool(profiles.schedule().get("confirmed"))
    return best


# ---------------------------------------------------------------------------
# Шанс на грант — те же данные, что у калькулятора бота (universities.gop_stats, общий конкурс 2026)
# ---------------------------------------------------------------------------
def chance(group: str, score: int) -> dict:
    stats = sorted(U.gop_stats(group).items(), key=lambda kv: kv[1]["kz_min"])
    items = []
    for gop, st in stats:
        with_grants = {s: u for s, u in st["unis"].items() if u}
        ok = [s for s, u in with_grants.items() if score >= u["min"]]
        items.append({"gop": gop, "kz_min": st["kz_min"], "pass": score >= st["kz_min"], "gap": max(0, st["kz_min"] - score),
                      "unis_ok": len(ok), "unis_with_grants": len(with_grants), "unis_total": len(st["programs"])})
    passed = [i for i in items if i["pass"]]
    missing = [i for i in items if not i["pass"]]
    return {"group": group, "score": score, "groups_total": len(items), "groups_pass": len(passed),
            "nearest_gap": min((i["gap"] for i in missing), default=0), "items": items,
            "data_as_of": config.DATA_AS_OF, "data_as_of_kz": config.DATA_AS_OF_KZ}


def last_score(user_id: int) -> dict | None:
    rows = profiles.scores(user_id)
    if not rows:
        return None
    ent = [r for r in rows if r["kind"] == "ent"]
    r = (ent or rows)[-1]
    return {"total": r["total"], "kind": r["kind"], "taken_on": r["taken_on"]}


# ---------------------------------------------------------------------------
# Вузы: краткая карточка для списка и подробная страница
# ---------------------------------------------------------------------------
def _short_info(slug: str, progs: list[dict]) -> dict:
    prices = [p["price_kzt"] for p in progs if p.get("price_kzt")]
    grants_2026 = sum((p.get("grant_2026") or {}).get("count") or 0 for p in progs)
    return {"programs": len(progs), "price_from": min(prices) if prices else None, "has_grants": grants_2026 > 0}


def uni_brief(slug: str, lang: str, group: str | None = None, direction: str | None = None) -> dict:
    u = U.UNIS[slug]
    return {"slug": slug, "short": u["short"], "name": U.uni_name(slug, lang), "city": u["city"],
            "type": u.get("type") or "", **_short_info(slug, _programs(slug, group, direction))}


def _search_slugs(q: str) -> list[str]:
    q = q.strip().lower()
    if not q:
        return list(U.UNIS)
    found = []
    for slug, u in U.UNIS.items():
        hay = " ".join([u["short"], u["name_ru"], u.get("name_kz", ""), u["city"], *u.get("aliases", [])]).lower()
        if q in hay:
            found.append(slug)
    try:
        matched, _ = U.match_unis(q)
    except Exception:  # поиск по сокращениям — дополнение, без него обычный поиск всё равно работает
        logger.exception("match_unis не сработал для %r", q)
        matched = []
    return found + [s for s in matched if s not in found]


def program_view(p: dict, lang: str) -> dict:
    g = p.get("grant_2026") or {}
    return {"key": p["key"], "name": U.prog_name(p, lang), "code": p.get("code"), "ent": p.get("ent_subjects") or "",
            "price": U.price_text(p, lang), "duration": U.duration_text(p, lang) if p.get("duration") else "",
            "grant": {"gop": g.get("gop"), "count": g.get("count"), "min": g.get("min"), "kz_min": g.get("kz_min")} if g else None,
            "url": p.get("url")}


def uni_details(slug: str, lang: str, group: str | None, direction: str | None) -> dict:
    u = U.UNIS[slug]
    progs = _programs(slug, group, direction)
    adm = u.get("admissions") or {}
    return {**uni_brief(slug, lang, group, direction), "notes": u.get("notes") or "", "price_note": u.get("price_note") or "",
            "links": U.links(slug), "phones": adm.get("phones") or [], "email": adm.get("email"),
            "address": adm.get("address"), "source": u.get("source") or "", "checked_on": u.get("checked_on") or "",
            "filtered": bool(group or direction), "programs_all": len(u["programs"]),
            "list": [program_view(p, lang) for p in progs]}


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
def _strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def meta(lang: str) -> dict:
    kz = lang == "kz"
    cities = sorted({u["city"] for u in U.UNIS.values() if u.get("city")})
    sch = profiles.schedule()
    about = _strip_html(bot_t(lang, "about")).split("Команды:")[0].split("Командалар:")[0].strip()
    return {
        "cities": cities,
        "groups": [{"key": g, "name": U.ENT_LABELS[g][lang]} for g in U.all_groups()],
        "directions": [{"key": k, "name": d[lang]} for k, d in DIRECTIONS.items()],
        "quotas": [{"key": q, "name": grants.SHORT[q][kz].split(" ", 1)[1], "full": grants.label(q, lang)}
                   for q in grants.PROFILE_QUOTAS],
        "schedule_note": sch["note_kz" if kz else "note_ru"], "schedule_confirmed": bool(sch.get("confirmed")),
        "about": about, "unis_total": len(U.UNIS),
        "programs_total": sum(len(u["programs"]) for u in U.UNIS.values()),
        "data_as_of": config.DATA_AS_OF_KZ if kz else config.DATA_AS_OF,
    }


async def api_bootstrap(request: web.Request) -> web.Response:
    user = _user(request)
    p = profiles.get(user["id"]) if user else None
    lang = _lang(request, p, user)
    out = {"lang": lang, "telegram": bool(user), "first_name": (user or {}).get("first_name"), "meta": meta(lang),
           "profile": None, "chance": None,
           "deadline": next_deadline(lang, profiles.user_sessions(p) if p else None)}
    if p:
        score = last_score(user["id"])
        out["profile"] = {"name": p.get("name"), "city": p.get("city"), "ent_group": p.get("ent_group"),
                          "ent_group_name": U.ENT_LABELS[p["ent_group"]][lang] if p.get("ent_group") in U.ENT_LABELS else None,
                          "quotas": grants.parse(p.get("quota")), "reminders": bool(p.get("reminders")),
                          "sessions": profiles.user_sessions(p), "score": score,
                          "target_uni": p.get("target_uni") if p.get("target_uni") in U.UNIS else None}
        if score and p.get("ent_group") in U.ENT_LABELS:
            out["chance"] = chance(p["ent_group"], score["total"])
    return web.json_response(out)


async def api_unis(request: web.Request) -> web.Response:
    qs = request.query
    user = _user(request)
    p = profiles.get(user["id"]) if user else None
    lang = _lang(request, p, user)
    group = qs.get("group") if qs.get("group") in U.ENT_LABELS else None
    direction = qs.get("dir") if qs.get("dir") in DIRECTIONS else None
    slugs = _search_slugs(qs.get("q", "")[:80])
    if qs.get("slugs") is not None:  # избранное: список вузов в заданном порядке
        wanted = [s for s in qs["slugs"].split(",") if s in U.UNIS]
        slugs = [s for s in wanted if s in set(slugs)]
    if qs.get("city"):
        slugs = [s for s in slugs if U.UNIS[s]["city"] == qs["city"]]
    if group or direction:
        slugs = [s for s in slugs if _programs(s, group, direction)]
    if qs.get("grants") == "1":
        slugs = [s for s in slugs if _short_info(s, _programs(s, group, direction))["has_grants"]]
    if qs.get("slugs") is None and not qs.get("q"):
        slugs = U.ordered(slugs, U.region_of(p.get("city")) if p else None)
    try:
        offset = max(0, int(qs.get("offset", 0)))
    except ValueError:
        offset = 0
    page = slugs[offset:offset + PAGE_SIZE]
    return web.json_response({"total": len(slugs), "offset": offset,
                              "items": [uni_brief(s, lang, group, direction) for s in page]})


async def api_uni(request: web.Request) -> web.Response:
    slug = request.match_info["slug"]
    if slug not in U.UNIS:
        raise web.HTTPNotFound()
    qs = request.query
    group = qs.get("group") if qs.get("group") in U.ENT_LABELS else None
    direction = qs.get("dir") if qs.get("dir") in DIRECTIONS else None
    return web.json_response(uni_details(slug, _lang(request), group, direction))


async def api_chance(request: web.Request) -> web.Response:
    group = request.query.get("group")
    try:
        score = int(request.query.get("score", ""))
    except ValueError:
        score = -1
    if group not in U.ENT_LABELS or not 0 <= score <= U.MAX_ENT_SCORE:
        return web.json_response({"error": "bad_input"}, status=400)
    return web.json_response(chance(group, score))


async def api_dates(request: web.Request) -> web.Response:
    lang = _lang(request)
    sch = profiles.schedule()
    path = Path(__file__).parent / "knowledge" / "static" / f"dates_{lang}.md"
    if not path.exists():
        path = path.with_name("dates_ru.md")
    return web.json_response({"sessions": sessions_info(lang), "note": sch["note_kz" if lang == "kz" else "note_ru"],
                              "confirmed": bool(sch.get("confirmed")), "source": sch.get("source", ""),
                              "updated": sch.get("updated"), "more": path.read_text(encoding="utf-8")})


async def api_reminders(request: web.Request) -> web.Response:
    """Включить или выключить напоминания о сроках ЕНТ — то же поле, что в профиле бота."""
    user = _user(request)
    if not user:
        raise web.HTTPUnauthorized()
    if not profiles.get(user["id"]):
        return web.json_response({"error": "no_profile"}, status=409)
    body = await request.json()
    profiles.update(user["id"], reminders=1 if body.get("on") else 0)
    return web.json_response({"ok": True, "reminders": bool(body.get("on"))})


async def api_open_profile(request: web.Request) -> web.Response:
    """Присылает в чат страницу профиля из бота (там её можно заполнить и изменить) — Mini App после этого закрывается."""
    user = _user(request)
    if not user:
        raise web.HTTPUnauthorized()
    p = profiles.get(user["id"])
    lang = _lang(request, p, user)
    await profile_bot.show_page(SimpleNamespace(bot=request.app["bot"]), user["id"], lang)
    return web.json_response({"ok": True})


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


def build_app(bot=None) -> web.Application:
    app = web.Application()
    app["bot"] = bot
    app.router.add_get("/", index)
    app.router.add_get("/api/bootstrap", api_bootstrap)
    app.router.add_get("/api/unis", api_unis)
    app.router.add_get("/api/uni/{slug}", api_uni)
    app.router.add_get("/api/chance", api_chance)
    app.router.add_get("/api/dates", api_dates)
    app.router.add_post("/api/reminders", api_reminders)
    app.router.add_post("/api/open_profile", api_open_profile)
    app.router.add_static("/static/", STATIC_DIR)
    return app


_state: dict = {}  # запущенный веб-сервер (не в bot_data: тот сохраняется в файл)


async def start(application) -> None:
    """Запускается из post_init бота: веб-сервер на порту WEBAPP_PORT и кнопка «Открыть» рядом с полем ввода."""
    if not config.WEBAPP_ENABLED:
        return
    runner = web.AppRunner(build_app(application.bot))
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", config.WEBAPP_PORT).start()
    _state["runner"] = runner
    logger.info("Mini App: веб-сервер слушает порт %s", config.WEBAPP_PORT)
    if config.WEBAPP_URL:
        from telegram import MenuButtonWebApp, WebAppInfo
        await application.bot.set_chat_menu_button(menu_button=MenuButtonWebApp("Pro4U", WebAppInfo(config.WEBAPP_URL)))
        logger.info("Mini App: кнопка меню ведёт на %s", config.WEBAPP_URL)


async def stop(application) -> None:
    runner = _state.pop("runner", None)
    if runner:
        await runner.cleanup()


if __name__ == "__main__":  # локальный просмотр без бота: python webapp.py → http://localhost:8080
    logging.basicConfig(level=logging.INFO)
    web.run_app(build_app(), port=config.WEBAPP_PORT)
