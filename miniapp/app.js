// Pro4U Mini App. Данные берутся из API бота (webapp.py), «Избранное» — из облака Telegram (CloudStorage).
(function () {
  "use strict";

  const tg = window.Telegram && window.Telegram.WebApp;
  const initData = (tg && tg.initData) || "";

  // ---------------------------------------------------------------- тексты
  const T = {
    ru: {
      hello: "Привет, {name}!", hello_anon: "Привет!",
      nav_all: "Все вузы", nav_special: "Особый приём", nav_fav: "Избранное", nav_about: "О проекте",
      tab_home: "Главная", tab_fav: "Избранное", tab_notif: "Уведомления", tab_profile: "Профиль",
      path_title: "Твой путь к вузу",
      path_sub: "Шанс на грант, сроки ЕНТ и сохранённые вузы",
      st_chance: "Шанс на грант", st_deadline: "Дедлайн ЕНТ", st_saved: "Сохранено",
      chance_value: "{pass} из {total}", chance_groups: "групп · итоги 2026", chance_hint: "по итогам 2026",
      chance_empty: "Посчитать", chance_add: "Внести балл", chance_nodata: "нет данных",
      saved_hint: "вузов", deadline_none: "—",
      btn_profile: "Мой профиль",
      search_ph: "Название вуза, сокращение или город", filters: "Фильтры",
      directions: "Популярные направления",
      deadline_title: "Ближайший срок",
      dl_reg: "{session}: приём заявлений",
      dl_starts: "начнётся через {n}", dl_left: "осталось {n}", dl_today: "сегодня последний день",
      dl_starts_today: "начинается сегодня",
      more: "Подробнее", approx: "Даты ориентировочные",
      results: "Вузы", found: "Найдено: {n}", show_more: "Показать ещё",
      nothing: "Ничего не нашлось. Попробуй изменить запрос или фильтры.",
      programs: "{n} {w}", price_from: "от {p} в год", has_grants: "гранты 2026",
      f_city: "Город", f_any_city: "Все города", f_group: "Предметы ЕНТ", f_any_group: "Любые предметы",
      f_grants: "Только вузы, где в 2026 году были гранты", f_apply: "Показать", f_reset: "Сбросить",
      back: "Назад",
      u_programs: "Программы", u_programs_dir: "Программы по выбранным фильтрам", u_all_programs: "Все программы ({n})",
      u_site: "Сайт вуза", u_admission: "Приёмная комиссия", u_source: "Источник", u_checked: "проверено",
      u_price: "Стоимость", u_address: "Адрес",
      g_line: "Грант 2026: от {min} баллов · {count} {w}",
      g_none: "В 2026 году грантов в этот вуз не было · по стране от {kz}",
      fav_add: "Добавлено в избранное", fav_del: "Убрано из избранного",
      fav_title: "Избранное", fav_empty: "Здесь пока пусто. Нажми ♡ у вуза, чтобы сохранить его.",
      fav_go: "Найти вуз",
      p_title: "Мой профиль", p_none: "Профиль ещё не создан",
      p_none_text: "Заполни профиль в боте — тогда здесь появятся твой шанс на грант и твои сроки ЕНТ.",
      p_create: "Заполнить в боте", p_edit: "Изменить в боте",
      p_city: "Город", p_group: "Предметы ЕНТ", p_score: "Последний балл", p_quotas: "Квоты", p_empty: "не указано",
      p_mock: "пробный тест", p_ent: "ЕНТ",
      p_outside: "Открой Pro4U в Telegram, чтобы видеть свой профиль. Калькулятор шанса работает и здесь.",
      p_sent: "Профиль отправлен в чат с ботом",
      c_title: "Шанс на грант", c_group: "Предметы ЕНТ", c_score: "Балл ЕНТ (0–140)", c_calc: "Посчитать",
      c_bad: "Выбери предметы и введи балл от 0 до 140",
      c_summary: "С баллом {score} грант давали в {pass} из {total} {w}",
      c_none: "По этим предметам данных о грантах нет.",
      c_ok: "проходишь", c_gap: "не хватает {n}", c_from: "по стране от {min}",
      c_unis: "вузов, куда брали с таким баллом: {ok} из {all}",
      c_note: "Это итоги общего конкурса 2026 года, а не гарантия: в следующем году границы будут другими. По квоте проходной балл часто ниже.",
      c_asof: "Данные на {d}",
      n_title: "Уведомления", n_sessions: "Сроки ЕНТ", n_reg: "Заявления", n_test: "Тестирование",
      n_reminders: "Напоминания о сроках ЕНТ", n_rem_text: "Бот пришлёт напоминание в чат за неделю, за день и в день срока.",
      n_rem_none: "Напоминания приходят в чат с ботом, когда заполнен профиль.",
      n_next: "ближайший", n_done: "прошло", n_from: "с {d}", n_more: "Другие важные даты", n_source: "Источник",
      s_title: "Особый приём",
      s_intro: "По квоте проходит отдельный конкурс на грант, и проходной балл там часто ниже, чем в общем конкурсе. Право на квоту подтверждают документами при подаче заявления на грант.",
      s_list: "Квоты на грант", s_yours: "твоя квота", s_mark: "Отметить квоту в профиле",
      s_calc: "Шанс с учётом квоты бот считает в разделе «Шанс на грант».",
      a_title: "О проекте", a_stats: "{u} вузов · {p} программ · данные на {d}",
      only_tg: "Это работает только внутри Telegram",
      error: "Не удалось загрузить данные. Проверь интернет и попробуй ещё раз.", retry: "Повторить",
    },
    kz: {
      hello: "Сәлем, {name}!", hello_anon: "Сәлем!",
      nav_all: "Барлық ЖОО", nav_special: "Ерекше қабылдау", nav_fav: "Таңдаулылар", nav_about: "Жоба туралы",
      tab_home: "Басты бет", tab_fav: "Таңдаулылар", tab_notif: "Хабарламалар", tab_profile: "Профиль",
      path_title: "ЖОО-ға жолың",
      path_sub: "Грантқа мүмкіндік, ҰБТ мерзімдері және сақталған ЖОО",
      st_chance: "Грантқа мүмкіндік", st_deadline: "ҰБТ мерзімі", st_saved: "Сақталған",
      chance_value: "{pass} / {total}", chance_groups: "топ · 2026 жыл", chance_hint: "2026 жылғы деректер",
      chance_empty: "Есептеу", chance_add: "Балл енгізу", chance_nodata: "дерек жоқ",
      saved_hint: "ЖОО", deadline_none: "—",
      btn_profile: "Менің профилім",
      search_ph: "ЖОО атауы, қысқартуы немесе қала", filters: "Сүзгілер",
      directions: "Танымал бағыттар",
      deadline_title: "Ең жақын мерзім",
      dl_reg: "{session}: өтініш қабылдау",
      dl_starts: "басталуына {n} қалды", dl_left: "аяқталуына {n} қалды", dl_today: "бүгін — соңғы күн",
      dl_starts_today: "бүгін басталады",
      more: "Толығырақ", approx: "Күндер болжамды",
      results: "ЖОО тізімі", found: "Табылды: {n}", show_more: "Тағы көрсету",
      nothing: "Ештеңе табылмады. Сұрауды не сүзгілерді өзгертіп көр.",
      programs: "{n} {w}", price_from: "жылына {p} бастап", has_grants: "2026 гранттары",
      f_city: "Қала", f_any_city: "Барлық қала", f_group: "ҰБТ пәндері", f_any_group: "Кез келген пән",
      f_grants: "Тек 2026 жылы гранты болған ЖОО", f_apply: "Көрсету", f_reset: "Тазалау",
      back: "Артқа",
      u_programs: "Бағдарламалар", u_programs_dir: "Таңдалған сүзгілер бойынша бағдарламалар", u_all_programs: "Барлық бағдарлама ({n})",
      u_site: "ЖОО сайты", u_admission: "Қабылдау комиссиясы", u_source: "Дереккөз", u_checked: "тексерілді",
      u_price: "Оқу ақысы", u_address: "Мекенжайы",
      g_line: "Грант 2026: {min} балдан · {count} {w}",
      g_none: "2026 жылы бұл ЖОО-ға грант берілмеген · ел бойынша {kz} балдан",
      fav_add: "Таңдаулыларға қосылды", fav_del: "Таңдаулылардан алынды",
      fav_title: "Таңдаулылар", fav_empty: "Әзірге бос. ЖОО-ны сақтау үшін ♡ белгісін бас.",
      fav_go: "ЖОО іздеу",
      p_title: "Менің профилім", p_none: "Профиль әлі жоқ",
      p_none_text: "Профильді ботта толтыр — сонда грантқа мүмкіндігің мен ҰБТ мерзімдерің осында көрінеді.",
      p_create: "Ботта толтыру", p_edit: "Ботта өзгерту",
      p_city: "Қала", p_group: "ҰБТ пәндері", p_score: "Соңғы балл", p_quotas: "Квоталар", p_empty: "көрсетілмеген",
      p_mock: "сынақ тест", p_ent: "ҰБТ",
      p_outside: "Профиліңді көру үшін Pro4U-ды Telegram-да аш. Мүмкіндік калькуляторы мұнда да істейді.",
      p_sent: "Профиль бот чатына жіберілді",
      c_title: "Грантқа мүмкіндік", c_group: "ҰБТ пәндері", c_score: "ҰБТ балы (0–140)", c_calc: "Есептеу",
      c_bad: "Пәндерді таңдап, 0-ден 140-қа дейін балл енгіз",
      c_summary: "{score} балмен грант {total} топтың {pass}-інде берілген",
      c_none: "Бұл пәндер бойынша грант деректері жоқ.",
      c_ok: "өтесің", c_gap: "{n} балл жетпейді", c_from: "ел бойынша {min} балдан",
      c_unis: "осы балмен грант берілген ЖОО: {all} ішінен {ok}",
      c_note: "Бұл 2026 жылғы жалпы конкурс нәтижелері, кепілдік емес: келесі жылы шекті балл өзгереді. Квота бойынша шекті балл жиі төмен болады.",
      c_asof: "Деректер: {d}",
      n_title: "Хабарламалар", n_sessions: "ҰБТ мерзімдері", n_reg: "Өтініш", n_test: "Тестілеу",
      n_reminders: "ҰБТ мерзімдері туралы еске салу", n_rem_text: "Бот мерзімге бір апта, бір күн қалғанда және сол күні чатқа еске салады.",
      n_rem_none: "Профиль толтырылса, еске салулар бот чатына келеді.",
      n_next: "ең жақын", n_done: "өтті", n_from: "{d} бастап", n_more: "Басқа маңызды күндер", n_source: "Дереккөз",
      s_title: "Ерекше қабылдау",
      s_intro: "Квота бойынша грантқа бөлек конкурс өтеді, онда шекті балл жалпы конкурстан жиі төмен болады. Квотаға құқықты грантқа өтініш бергенде құжатпен растайсың.",
      s_list: "Грантқа квоталар", s_yours: "сенің квотаң", s_mark: "Профильде квотаны белгілеу",
      s_calc: "Квотаны ескеріп мүмкіндікті бот «Грантқа мүмкіндік» бөлімінде есептейді.",
      a_title: "Жоба туралы", a_stats: "{u} ЖОО · {p} бағдарлама · деректер: {d}",
      only_tg: "Бұл тек Telegram ішінде жұмыс істейді",
      error: "Деректер жүктелмеді. Интернетті тексеріп, қайта көр.", retry: "Қайталау",
    },
  };

  const MONTHS = {
    ru: { long: ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
          short: ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"] },
    kz: { long: ["қаңтар", "ақпан", "наурыз", "сәуір", "мамыр", "маусым", "шілде", "тамыз", "қыркүйек", "қазан", "қараша", "желтоқсан"],
          short: ["қаң", "ақп", "нау", "сәу", "мам", "мау", "шіл", "там", "қыр", "қаз", "қар", "жел"] },
  };

  // ---------------------------------------------------------------- иконки
  const ICONS = {
    home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
    heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    bell: '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    left: '<path d="m15 18-6-6 6-6"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    check: '<path d="m5 12 5 5 9-10"/>',
    external: '<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
    phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
    it: '<path d="m8 7-5 5 5 5M16 7l5 5-5 5"/>',
    med: '<path d="M10 3h4v7h7v4h-7v7h-4v-7H3v-4h7z"/>',
    law: '<path d="M12 3v18M8 21h8M5 7h14M5 7l-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z"/>',
    design: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    business: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
    eng: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9 7 7M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/>',
  };
  const icon = (name, cls) => `<svg class="i${cls ? " " + cls : ""}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;

  // ---------------------------------------------------------------- состояние
  const S = {
    lang: "ru", boot: null, view: "home", prevView: "home", favs: [],
    filters: { q: "", city: "", group: "", dir: "", grants: false },
    list: { items: [], total: 0, offset: 0, key: "" }, uni: null, uniAll: false, scroll: {},
    calc: null, dates: null,
  };

  const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const t = (key, vars) => {
    let s = (T[S.lang] && T[S.lang][key]) || T.ru[key] || key;
    if (vars) for (const k in vars) s = s.split("{" + k + "}").join(vars[k]);
    return s;
  };
  const $ = (sel) => document.querySelector(sel);

  function plural(n, forms) {
    if (S.lang === "kz") return forms[0];
    const a = n % 10, b = n % 100;
    if (a === 1 && b !== 11) return forms[0];
    if (a >= 2 && a <= 4 && (b < 12 || b > 14)) return forms[1];
    return forms[2];
  }
  const daysText = (n) => `${n} ${S.lang === "kz" ? "күн" : plural(n, ["день", "дня", "дней"])}`;
  const programsWord = (n) => (S.lang === "kz" ? "бағдарлама" : plural(n, ["программа", "программы", "программ"]));
  const grantsWord = (n) => (S.lang === "kz" ? "грант" : plural(n, ["грант", "гранта", "грантов"]));
  const groupsWord = (n) => (S.lang === "kz" ? "" : plural(n, ["группе", "группах", "группах"]));
  const money = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ") + " ₸";

  function parseDate(iso) { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d); }
  function fmtDate(iso, short) {
    if (!iso) return "";
    const d = parseDate(iso), m = MONTHS[S.lang][short ? "short" : "long"][d.getMonth()];
    return `${d.getDate()} ${m}`;
  }
  function fmtRange(a, b) {
    if (!a) return "";
    if (!b) return t("n_from", { d: fmtDate(a) });
    const da = parseDate(a), db = parseDate(b);
    if (da.getMonth() === db.getMonth()) return `${da.getDate()}–${fmtDate(b)}`;
    return `${fmtDate(a)} – ${fmtDate(b)}`;
  }

  // ---------------------------------------------------------------- API
  async function api(path, params, opts) {
    const url = new URL(path, location.href);
    if (S.boot) url.searchParams.set("lang", S.lang);  // до первого ответа язык выбирает сервер (профиль или Telegram)
    if (params) for (const k in params) if (params[k] !== "" && params[k] != null && params[k] !== false) url.searchParams.set(k, params[k] === true ? "1" : params[k]);
    const res = await fetch(url, { method: (opts && opts.method) || "GET", headers: { "X-Telegram-Init-Data": initData, "Content-Type": "application/json" },
      body: opts && opts.body ? JSON.stringify(opts.body) : undefined });
    if (!res.ok) throw new Error("HTTP " + res.status);
    return res.json();
  }

  // ---------------------------------------------------------------- избранное (облако Telegram, иначе — браузер)
  const FAV_KEY = "favorites";
  const cloud = tg && tg.CloudStorage && tg.isVersionAtLeast && tg.isVersionAtLeast("6.9") ? tg.CloudStorage : null;
  function loadFavs() {
    return new Promise((resolve) => {
      const done = (v) => resolve((v || "").split(",").filter(Boolean));
      if (cloud) { cloud.getItem(FAV_KEY, (err, v) => done(err ? "" : v)); return; }
      try { done(localStorage.getItem(FAV_KEY)); } catch (e) { done(""); }
    });
  }
  function saveFavs() {
    const v = S.favs.join(",");
    if (cloud) { cloud.setItem(FAV_KEY, v); return; }
    try { localStorage.setItem(FAV_KEY, v); } catch (e) { /* без хранилища — избранное живёт до закрытия */ }
  }
  function toggleFav(slug) {
    const on = S.favs.includes(slug);
    S.favs = on ? S.favs.filter((s) => s !== slug) : [slug, ...S.favs];
    saveFavs();
    haptic("light");
    toast(t(on ? "fav_del" : "fav_add"));
    document.querySelectorAll(`[data-fav="${CSS.escape(slug)}"]`).forEach((b) => b.classList.toggle("on", !on));
    const saved = $("#saved-count"); if (saved) saved.textContent = S.favs.length;
    if (S.view === "favorites" && on) renderFavorites();
  }

  // ---------------------------------------------------------------- Telegram
  function haptic(kind) { try { tg && tg.HapticFeedback && tg.HapticFeedback.impactOccurred(kind); } catch (e) { /* нет вибрации */ } }
  let toastTimer;
  function toast(text) {
    let el = $(".toast");
    if (!el) { el = document.createElement("div"); el.className = "toast"; document.body.appendChild(el); }
    el.textContent = text; el.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, 1800);
  }
  async function openProfileInBot() {
    if (!S.boot.telegram) { toast(t("only_tg")); return; }
    try {
      await api("api/open_profile", null, { method: "POST" });
      toast(t("p_sent"));
      setTimeout(() => tg && tg.close(), 600);
    } catch (e) { toast(t("error")); }
  }
  function updateBackButton() {
    if (!tg || !tg.BackButton) return;
    if (S.view === "home") tg.BackButton.hide(); else tg.BackButton.show();
  }
  function goBack() {
    if (S.view === "uni") go(S.prevView || "home", { restore: true });
    else go("home", { restore: true });
  }

  // ---------------------------------------------------------------- навигация
  const TOP = [["all", "nav_all"], ["special", "nav_special"], ["favorites", "nav_fav"], ["about", "nav_about"]];
  const TABS = [["home", "tab_home", "home"], ["favorites", "tab_fav", "heart"], ["notifications", "tab_notif", "bell"], ["profile", "tab_profile", "user"]];

  function renderChrome() {
    const name = S.boot.profile && S.boot.profile.name ? S.boot.profile.name.split(" ")[0] : S.boot.first_name;
    $("#hello").textContent = name ? t("hello", { name }) : t("hello_anon");
    $("#topnav").innerHTML = TOP.map(([k, label]) => `<button data-go="${k}" class="${S.view === k ? "active" : ""}">${t(label)}</button>`).join("");
    $("#tabbar").innerHTML = TABS.map(([k, label, ic]) =>
      `<button data-go="${k}" class="${S.view === k || (S.view === "uni" && S.prevView === k) ? "active" : ""}">${icon(ic)}<span>${t(label)}</span></button>`).join("");
    document.documentElement.lang = S.lang === "kz" ? "kk" : "ru";
  }

  function go(view, opts) {
    S.scroll[S.view] = window.scrollY;
    if (view === "uni" && S.view !== "uni") S.prevView = S.view;  // куда вернёт «Назад» со страницы вуза
    S.view = view;
    renderChrome();
    updateBackButton();
    const fn = { home: renderHome, all: renderAll, special: renderSpecial, favorites: renderFavorites, about: renderAbout,
                 notifications: renderNotifications, profile: renderProfile, uni: renderUni }[view];
    fn(opts || {});
    const y = opts && opts.restore ? S.scroll[view] || 0 : 0;
    window.scrollTo(0, opts && opts.anchor ? window.scrollY : y);
  }

  // ---------------------------------------------------------------- главная
  function pathCard() {
    const b = S.boot, ch = b.chance;
    let chanceHtml;
    if (ch && ch.groups_total) chanceHtml = `<span class="value">${t("chance_value", { pass: ch.groups_pass, total: ch.groups_total })}</span><span class="hint">${t("chance_groups")}</span>`;
    else if (ch) chanceHtml = `<span class="value empty">${t("chance_nodata")}</span>`;
    else chanceHtml = `<span class="value empty">${t(b.profile ? "chance_add" : "chance_empty")}</span><span class="hint">${t("chance_hint")}</span>`;
    const dl = b.deadline;
    const dlHtml = dl ? `<span class="value">${fmtDate(dl.date, true)}</span><span class="hint">${dl.days === 0 ? t(dl.kind === "reg_end" ? "dl_today" : "dl_starts_today") : daysText(dl.days)}</span>`
                      : `<span class="value">${t("deadline_none")}</span>`;
    return `<section class="section"><div class="card">
      <h2>${t("path_title")}</h2>
      <div class="path-stats">
        <button class="stat" data-action="open-calc"><span class="label">${t("st_chance")}</span>${chanceHtml}</button>
        <button class="stat" data-action="open-dates"><span class="label">${t("st_deadline")}</span>${dlHtml}</button>
        <button class="stat" data-go="favorites"><span class="label">${t("st_saved")}</span><span class="value" id="saved-count">${S.favs.length}</span><span class="hint">${t("saved_hint")}</span></button>
      </div>
      <button class="btn btn-primary btn-block" data-go="profile">${icon("user", "sm")}${t("btn_profile")}</button>
    </div></section>`;
  }

  function searchBlock() {
    const n = (S.filters.city ? 1 : 0) + (S.filters.group ? 1 : 0) + (S.filters.grants ? 1 : 0);
    return `<section class="section">
      <div class="search">
        <label class="search-box">${icon("search")}<input id="q" type="search" enterkeyhint="search" autocomplete="off" placeholder="${t("search_ph")}" value="${esc(S.filters.q)}">
          <button class="clear-btn" data-action="clear-q" aria-label="×" ${S.filters.q ? "" : "hidden"}>${icon("x", "sm")}</button></label>
        <button class="icon-btn ${n ? "on" : ""}" data-action="open-filters" aria-label="${t("filters")}">${icon("sliders")}${n ? `<span class="badge">${n}</span>` : ""}</button>
      </div>
      <div class="active-filters" id="active-filters"></div>
    </section>`;
  }

  function directionsBlock() {
    return `<section class="section"><div class="section-head"><h2>${t("directions")}</h2></div>
      <div class="chips">${S.boot.meta.directions.map((d) =>
        `<button class="chip ${S.filters.dir === d.key ? "active" : ""}" data-dir="${d.key}">${icon(d.key, "sm")}${esc(d.name)}</button>`).join("")}</div></section>`;
  }

  function deadlineBlock() {
    const dl = S.boot.deadline;
    if (!dl) return "";
    let when;
    if (dl.kind === "reg_start") when = dl.days === 0 ? t("dl_starts_today") : t("dl_starts", { n: daysText(dl.days) });
    else when = dl.days === 0 ? t("dl_today") : t("dl_left", { n: daysText(dl.days) });
    return `<section class="section"><div class="card deadline">
      <div class="ico">${icon("calendar")}</div>
      <div class="body">
        <div class="title">${esc(t("dl_reg", { session: dl.session }))}</div>
        <div class="muted small">${fmtRange(dl.reg_start, dl.reg_end)} · <span class="days">${when}</span></div>
        ${dl.confirmed ? "" : `<div class="small" style="color:var(--faint)">${t("approx")}</div>`}
      </div>
      <button class="link-btn" data-action="open-dates">${t("more")}</button>
    </div></section>`;
  }

  function resultsBlock() {
    return `<section class="section"><div class="section-head"><h2>${t("results")}</h2><span class="muted small" id="found"></span></div>
      <div id="results"><div class="loading">…</div></div></section>`;
  }

  function renderHome(opts) {
    $("#view").innerHTML = pathCard() + searchBlock() + directionsBlock() + deadlineBlock() + resultsBlock();
    bindSearch();
    loadList(false, opts.restore);
  }

  function renderAll(opts) {
    $("#view").innerHTML = `<h1>${t("nav_all")}</h1>` + searchBlock() + directionsBlock() + resultsBlock();
    bindSearch();
    loadList(false, opts.restore);
  }

  // ---------------------------------------------------------------- список вузов
  function listParams() {
    const f = S.filters;
    return { q: f.q.trim(), city: f.city, group: f.group, dir: f.dir, grants: f.grants };
  }

  function uniCard(u) {
    const info = [];
    if (u.type) info.push(esc(u.type));
    info.push(t("programs", { n: u.programs, w: programsWord(u.programs) }));
    if (u.price_from) info.push(t("price_from", { p: money(u.price_from) }));
    if (u.has_grants) info.push(`<span class="grant">${t("has_grants")}</span>`);
    return `<div class="card uni" data-uni="${esc(u.slug)}">
      <div class="uni-main">
        <div class="uni-name">${esc(u.name)}</div>
        <div class="uni-city">${icon("pin", "sm")}${esc(u.city)}</div>
        <div class="uni-info">${info.map((x) => `<span>${x}</span>`).join("")}</div>
      </div>
      <button class="fav ${S.favs.includes(u.slug) ? "on" : ""}" data-fav="${esc(u.slug)}" aria-label="♡">${icon("heart")}</button>
    </div>`;
  }

  function renderActiveFilters() {
    const box = $("#active-filters");
    if (!box) return;
    const f = S.filters, m = S.boot.meta, tags = [];
    if (f.city) tags.push(["city", f.city]);
    if (f.group) tags.push(["group", (m.groups.find((g) => g.key === f.group) || {}).name]);
    if (f.grants) tags.push(["grants", t("has_grants")]);
    box.innerHTML = tags.map(([k, label]) => `<button class="tag" data-unset="${k}">${esc(label)}${icon("x", "sm")}</button>`).join("");
    box.hidden = !tags.length;
  }

  let listSeq = 0;
  async function loadList(append, useCache) {
    renderActiveFilters();
    const params = listParams(), key = JSON.stringify(params);
    const box = $("#results");
    if (useCache && S.list.key === key && S.list.items.length) { drawList(); return; }
    const offset = append ? S.list.items.length : 0;
    const seq = ++listSeq;
    if (!append) box.innerHTML = '<div class="loading">…</div>';
    try {
      const data = await api("api/unis", { ...params, offset });
      if (seq !== listSeq) return;  // пришёл ответ на старый запрос — пропускаем
      S.list = { key, total: data.total, items: append ? S.list.items.concat(data.items) : data.items };
      drawList();
    } catch (e) {
      if (seq === listSeq) box.innerHTML = errorHtml("reload-list");
    }
  }

  function drawList() {
    const box = $("#results");
    if (!box) return;
    const found = $("#found"); if (found) found.textContent = t("found", { n: S.list.total });
    if (!S.list.items.length) { box.innerHTML = `<div class="empty-state">${t("nothing")}</div>`; return; }
    box.innerHTML = S.list.items.map(uniCard).join("") +
      (S.list.items.length < S.list.total ? `<button class="btn btn-line btn-block more" data-action="more">${t("show_more")}</button>` : "");
  }

  const errorHtml = (action) => `<div class="empty-state">${t("error")}<div style="margin-top:10px"><button class="btn btn-line" data-action="${action}">${t("retry")}</button></div></div>`;

  let searchTimer;
  function bindSearch() {
    const input = $("#q");
    if (!input) return;
    input.addEventListener("input", () => {
      S.filters.q = input.value;
      const clear = input.parentElement.querySelector(".clear-btn"); if (clear) clear.hidden = !input.value;
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => loadList(false), 300);
    });
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
  }

  // ---------------------------------------------------------------- страница вуза
  async function renderUni(opts) {
    const slug = opts.slug || (S.uni && S.uni.slug);
    $("#view").innerHTML = `<button class="back" data-action="back">${icon("left", "sm")}${t("back")}</button><div class="loading">…</div>`;
    try {
      const params = S.uniAll ? {} : { group: S.filters.group, dir: S.filters.dir };
      S.uni = await api("api/uni/" + encodeURIComponent(slug), params);
    } catch (e) {
      $("#view").innerHTML = `<button class="back" data-action="back">${icon("left", "sm")}${t("back")}</button>` + errorHtml("reload-uni");
      S.uni = { slug };
      return;
    }
    const u = S.uni, links = u.links || {};
    const programs = u.list.map((p) => {
      let grant = "";
      if (p.grant && p.grant.count) grant = `<div class="program-grant">${t("g_line", { min: p.grant.min, count: p.grant.count, w: grantsWord(p.grant.count) })}</div>`;
      else if (p.grant && p.grant.kz_min != null) grant = `<div class="program-grant none">${t("g_none", { kz: p.grant.kz_min })}</div>`;
      const meta = [p.ent, p.price, p.duration].filter(Boolean).map(esc).join(" · ");
      return `<div class="program"><div class="program-name">${esc(p.name)}</div><div class="program-meta">${meta}</div>${grant}</div>`;
    }).join("");
    const contacts = [];
    if (links.site) contacts.push(`<a class="btn btn-line" href="${esc(links.site)}" data-ext>${icon("external", "sm")}${t("u_site")}</a>`);
    if (links.admission && links.admission !== links.site) contacts.push(`<a class="btn btn-line" href="${esc(links.admission)}" data-ext>${icon("external", "sm")}${t("u_admission")}</a>`);
    (u.phones || []).slice(0, 2).forEach((ph) => contacts.push(`<a class="btn btn-line" href="tel:${esc(ph.replace(/[^+\d]/g, ""))}">${icon("phone", "sm")}${esc(ph)}</a>`));
    $("#view").innerHTML = `
      <button class="back" data-action="back">${icon("left", "sm")}${t("back")}</button>
      <div class="card">
        <div class="uni" style="cursor:default">
          <div class="uni-main"><h1>${esc(u.name)}</h1><div class="uni-city">${icon("pin", "sm")}${esc(u.city)}${u.type ? " · " + esc(u.type) : ""}</div></div>
          <button class="fav ${S.favs.includes(u.slug) ? "on" : ""}" data-fav="${esc(u.slug)}" aria-label="♡">${icon("heart")}</button>
        </div>
        ${u.notes ? `<p class="muted" style="margin:10px 0 0">${esc(u.notes)}</p>` : ""}
        ${u.price_note ? `<dl class="kv" style="margin-top:10px"><dt>${t("u_price")}</dt><dd>${esc(u.price_note)}</dd></dl>` : ""}
        ${u.address ? `<dl class="kv" style="margin-top:6px"><dt>${t("u_address")}</dt><dd>${esc(u.address)}</dd></dl>` : ""}
        ${contacts.length ? `<div class="links">${contacts.join("")}</div>` : ""}
      </div>
      <section class="section">
        <div class="section-head"><h2>${t(u.filtered ? "u_programs_dir" : "u_programs")} · ${u.list.length}</h2>
          ${u.filtered ? `<button class="link-btn" data-action="uni-all">${t("u_all_programs", { n: u.programs_all })}</button>` : ""}</div>
        <div class="card">${programs || `<div class="muted">${t("nothing")}</div>`}</div>
      </section>
      ${u.source ? `<p class="note">${t("u_source")}: ${esc(u.source)}${u.checked_on ? ` · ${t("u_checked")} ${esc(u.checked_on)}` : ""}</p>` : ""}`;
  }

  // ---------------------------------------------------------------- избранное
  async function renderFavorites() {
    if (S.view !== "favorites") return;
    $("#view").innerHTML = `<h1>${t("fav_title")}</h1><div id="fav-list" style="margin-top:12px"><div class="loading">…</div></div>`;
    const box = $("#fav-list");
    if (!S.favs.length) {
      box.innerHTML = `<div class="card empty-state">${t("fav_empty")}<div style="margin-top:12px"><button class="btn btn-primary" data-go="all">${icon("search", "sm")}${t("fav_go")}</button></div></div>`;
      return;
    }
    try {
      let items = [];
      for (let offset = 0; ; offset += 20) {  // избранного обычно немного, но на всякий случай — постранично
        const data = await api("api/unis", { slugs: S.favs.join(","), offset });
        items = items.concat(data.items);
        if (items.length >= data.total || !data.items.length) break;
      }
      if (S.view === "favorites") box.innerHTML = items.map(uniCard).join("");
    } catch (e) { box.innerHTML = errorHtml("reload-fav"); }
  }

  // ---------------------------------------------------------------- профиль и шанс на грант
  function renderProfile(opts) {
    const b = S.boot, p = b.profile, m = b.meta;
    let top;
    if (!b.telegram) top = `<div class="card"><p class="muted" style="margin:0">${t("p_outside")}</p></div>`;
    else if (!p) top = `<div class="card"><h2>${t("p_none")}</h2><p class="muted" style="margin:6px 0 12px">${t("p_none_text")}</p>
        <button class="btn btn-primary btn-block" data-action="open-profile">${t("p_create")}</button></div>`;
    else {
      const quotas = (p.quotas || []).map((q) => (m.quotas.find((x) => x.key === q) || {}).name).filter(Boolean);
      const score = p.score ? `${p.score.total} · ${t(p.score.kind === "ent" ? "p_ent" : "p_mock")}, ${fmtDate(p.score.taken_on)}` : "";
      const row = (label, val) => `<dt>${label}</dt><dd>${val ? esc(val) : `<span class="muted">${t("p_empty")}</span>`}</dd>`;
      top = `<div class="card"><h2>${esc(p.name || t("p_title"))}</h2>
        <dl class="kv" style="margin:10px 0 12px">${row(t("p_city"), p.city)}${row(t("p_group"), p.ent_group_name)}${row(t("p_score"), score)}${row(t("p_quotas"), quotas.join(", "))}</dl>
        <button class="btn btn-line btn-block" data-action="open-profile">${t("p_edit")}</button></div>`;
    }
    const calc = S.calc || {};
    const group = calc.group || (p && p.ent_group) || "";
    const score = calc.score != null ? calc.score : (p && p.score ? p.score.total : "");
    $("#view").innerHTML = `<h1>${t("p_title")}</h1><div style="margin-top:12px">${top}</div>
      <section class="section" id="calc"><div class="card">
        <h2 style="margin-bottom:10px">${t("c_title")}</h2>
        <label class="field"><span>${t("c_group")}</span><select id="c-group"><option value="">—</option>${m.groups.map((g) =>
          `<option value="${g.key}" ${g.key === group ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></label>
        <label class="field"><span>${t("c_score")}</span><input id="c-score" type="number" inputmode="numeric" min="0" max="140" value="${esc(score)}"></label>
        <button class="btn btn-primary btn-block" data-action="calc">${t("c_calc")}</button>
        <div id="c-result"></div>
      </div></section>`;
    if (calc.result) drawChance(calc.result);
    else if (b.chance && !S.calc) drawChance(b.chance);
    if (opts.anchor === "calc") setTimeout(() => $("#calc").scrollIntoView({ block: "start", behavior: "smooth" }), 50);
  }

  async function runCalc() {
    const group = $("#c-group").value, score = parseInt($("#c-score").value, 10);
    if (!group || isNaN(score) || score < 0 || score > 140) { toast(t("c_bad")); return; }
    $("#c-score").blur();
    $("#c-result").innerHTML = '<div class="loading">…</div>';
    try {
      const res = await api("api/chance", { group, score });
      S.calc = { group, score, result: res };
      drawChance(res);
    } catch (e) { $("#c-result").innerHTML = errorHtml("calc"); }
  }

  function drawChance(r) {
    const box = $("#c-result");
    if (!box) return;
    if (!r.groups_total) { box.innerHTML = `<p class="muted" style="margin:12px 0 0">${t("c_none")}</p>`; return; }
    const rows = r.items.map((i) => {
      const name = esc(i.gop);
      const st = i.pass ? `<span class="st ok">${icon("check", "sm")} ${t("c_ok")}</span>` : `<span class="st no">${t("c_gap", { n: i.gap })}</span>`;
      const unis = i.unis_with_grants ? `<div class="muted small">${t("c_unis", { ok: i.unis_ok, all: i.unis_with_grants })}</div>` : "";
      return `<div class="result-row"><div><div>${name}</div><div class="muted small">${t("c_from", { min: i.kz_min })}</div>${unis}</div>${st}</div>`;
    }).join("");
    box.innerHTML = `<div style="margin-top:16px">
      <div class="summary">${t("c_summary", { score: r.score, pass: r.groups_pass, total: r.groups_total, w: groupsWord(r.groups_total) }).trim()}</div>
      ${rows}
      <p class="note">${t("c_note")}<br>${t("c_asof", { d: S.lang === "kz" ? r.data_as_of_kz : r.data_as_of })}</p></div>`;
  }

  // ---------------------------------------------------------------- уведомления и сроки
  async function getDates() {
    if (!S.dates) S.dates = await api("api/dates");
    return S.dates;
  }

  function sessionsHtml(d) {
    const nextKey = S.boot.deadline ? S.boot.deadline.session : null;
    return d.sessions.map((s) => {
      const isNext = s.name === nextKey, done = s.stage === "done";
      return `<div class="timeline-item"><span class="dot ${isNext ? "next" : ""}"></span><div style="flex:1">
        <div style="font-weight:600">${esc(s.name)}${isNext ? ` <span class="days small">· ${t("n_next")}</span>` : ""}${done ? ` <span class="muted small">· ${t("n_done")}</span>` : ""}</div>
        <div class="muted small">${esc(s.purpose)}</div>
        <div class="small" style="margin-top:4px">${t("n_reg")}: ${fmtRange(s.reg_start, s.reg_end)}</div>
        <div class="small">${t("n_test")}: ${fmtRange(s.test_start, s.test_end)}</div></div></div>`;
    }).join("");
  }

  async function renderNotifications() {
    const p = S.boot.profile;
    let rem;
    if (p) rem = `<div class="card"><div class="toggle-row"><div><div style="font-weight:600">${t("n_reminders")}</div>
        <div class="muted small">${t("n_rem_text")}</div></div>
        <button class="switch ${p.reminders ? "on" : ""}" data-action="toggle-rem" role="switch" aria-checked="${p.reminders}"></button></div></div>`;
    else rem = `<div class="card"><div style="font-weight:600">${t("n_reminders")}</div><p class="muted small" style="margin:4px 0 12px">${t("n_rem_none")}</p>
        <button class="btn btn-primary btn-block" data-action="open-profile">${t("p_create")}</button></div>`;
    $("#view").innerHTML = `<h1>${t("n_title")}</h1><div style="margin-top:12px">${rem}</div>
      <section class="section"><div class="section-head"><h2>${t("n_sessions")}</h2></div><div class="card" id="n-sessions"><div class="loading">…</div></div></section>`;
    try {
      const d = await getDates();
      if (S.view !== "notifications") return;
      $("#n-sessions").innerHTML = sessionsHtml(d) + `<p class="note">${esc(d.note)}</p>`;
    } catch (e) { $("#n-sessions").innerHTML = errorHtml("reload-notif"); }
  }

  async function toggleReminders(btn) {
    const on = !btn.classList.contains("on");
    btn.classList.toggle("on", on);
    try {
      await api("api/reminders", null, { method: "POST", body: { on } });
      S.boot.profile.reminders = on;
      haptic("light");
    } catch (e) { btn.classList.toggle("on", !on); toast(t("error")); }
  }

  // ---------------------------------------------------------------- особый приём и о проекте
  function renderSpecial() {
    const mine = (S.boot.profile && S.boot.profile.quotas) || [];
    $("#view").innerHTML = `<h1>${t("s_title")}</h1>
      <div class="card" style="margin-top:12px"><p style="margin:0">${t("s_intro")}</p></div>
      <section class="section"><div class="section-head"><h2>${t("s_list")}</h2></div>
        <div class="card">${S.boot.meta.quotas.map((q) => {
          const on = mine.includes(q.key);
          return `<div class="list-row"><span class="check ${on ? "on" : ""}">${on ? icon("check", "sm") : ""}</span>
            <div style="flex:1"><div>${esc(q.name)}</div>${on ? `<div class="days small">${t("s_yours")}</div>` : ""}</div></div>`;
        }).join("")}</div></section>
      <section class="section"><button class="btn btn-primary btn-block" data-action="open-profile">${t("s_mark")}</button>
        <p class="note">${t("s_calc")}</p></section>`;
  }

  function renderAbout() {
    const m = S.boot.meta;
    $("#view").innerHTML = `<h1>${t("a_title")}</h1>
      <div class="card" style="margin-top:12px"><div class="pre">${esc(m.about)}</div>
      <p class="note">${t("a_stats", { u: m.unis_total, p: m.programs_total.toLocaleString("ru-RU"), d: m.data_as_of })}</p></div>`;
  }

  // ---------------------------------------------------------------- нижние листы
  function openSheet(html) {
    $("#sheet-root").innerHTML = `<div class="sheet-backdrop" data-action="close-sheet"><div class="sheet" role="dialog">${html}</div></div>`;
    document.body.style.overflow = "hidden";
  }
  function closeSheet() { $("#sheet-root").innerHTML = ""; document.body.style.overflow = ""; }
  const sheetHead = (title) => `<div class="sheet-head"><h2>${title}</h2><button class="clear-btn" data-action="close-sheet" aria-label="×">${icon("x")}</button></div>`;

  function openFilters() {
    const f = S.filters, m = S.boot.meta;
    openSheet(sheetHead(t("filters")) + `
      <label class="field"><span>${t("f_city")}</span><select id="f-city"><option value="">${t("f_any_city")}</option>${m.cities.map((c) =>
        `<option ${c === f.city ? "selected" : ""}>${esc(c)}</option>`).join("")}</select></label>
      <label class="field"><span>${t("f_group")}</span><select id="f-group"><option value="">${t("f_any_group")}</option>${m.groups.map((g) =>
        `<option value="${g.key}" ${g.key === f.group ? "selected" : ""}>${esc(g.name)}</option>`).join("")}</select></label>
      <div class="toggle-row"><span>${t("f_grants")}</span><button class="switch ${f.grants ? "on" : ""}" id="f-grants" data-action="toggle-switch" role="switch"></button></div>
      <div class="sheet-actions"><button class="btn btn-line" data-action="reset-filters">${t("f_reset")}</button>
        <button class="btn btn-primary" data-action="apply-filters">${t("f_apply")}</button></div>`);
  }

  async function openDates() {
    openSheet(sheetHead(t("n_sessions")) + '<div class="loading">…</div>');
    try {
      const d = await getDates();
      if (!$(".sheet")) return;
      $(".sheet").innerHTML = sheetHead(t("n_sessions")) + sessionsHtml(d) +
        `<p class="note">${esc(d.note)}</p>
        <h2 style="margin-top:16px">${t("n_more")}</h2><div class="pre small" style="margin-top:6px">${esc(d.more.replace(/^.*\n+/, ""))}</div>
        ${d.source ? `<p class="note">${t("n_source")}: ${esc(d.source)}</p>` : ""}`;
    } catch (e) { $(".sheet").innerHTML = sheetHead(t("n_sessions")) + errorHtml("open-dates"); }
  }

  // ---------------------------------------------------------------- события
  document.addEventListener("click", (e) => {
    const el = e.target.closest("[data-action],[data-go],[data-fav],[data-dir],[data-uni],[data-unset],a[data-ext]");
    if (!el) return;
    if (el.matches("a[data-ext]")) {  // внешние ссылки — через Telegram, чтобы не закрывать Mini App
      if (tg && tg.openLink) { e.preventDefault(); tg.openLink(el.href); }
      return;
    }
    if (el.dataset.fav) { e.stopPropagation(); toggleFav(el.dataset.fav); return; }
    if (el.dataset.go) { closeSheet(); go(el.dataset.go); return; }
    if (el.dataset.dir) {
      S.filters.dir = S.filters.dir === el.dataset.dir ? "" : el.dataset.dir;
      document.querySelectorAll("[data-dir]").forEach((c) => c.classList.toggle("active", c.dataset.dir === S.filters.dir));
      haptic("light");
      loadList(false);
      return;
    }
    if (el.dataset.unset) {
      const k = el.dataset.unset;
      S.filters[k] = k === "grants" ? false : "";
      go(S.view, { restore: true });
      return;
    }
    if (el.dataset.uni) { S.uniAll = false; go("uni", { slug: el.dataset.uni }); return; }
    const a = el.dataset.action;
    if (a === "close-sheet") { if (e.target === el || el.tagName === "BUTTON") closeSheet(); return; }
    if (a === "open-filters") openFilters();
    else if (a === "toggle-switch") el.classList.toggle("on");
    else if (a === "apply-filters" || a === "reset-filters") {
      if (a === "reset-filters") Object.assign(S.filters, { city: "", group: "", grants: false });
      else Object.assign(S.filters, { city: $("#f-city").value, group: $("#f-group").value, grants: $("#f-grants").classList.contains("on") });
      closeSheet();
      if (S.view !== "home" && S.view !== "all") go("all"); else go(S.view, { restore: true });
    }
    else if (a === "clear-q") { S.filters.q = ""; $("#q").value = ""; el.hidden = true; loadList(false); $("#q").focus(); }
    else if (a === "more") { el.disabled = true; loadList(true); }
    else if (a === "reload-list") loadList(false);
    else if (a === "reload-fav") renderFavorites();
    else if (a === "reload-notif") { S.dates = null; renderNotifications(); }
    else if (a === "reload-uni") renderUni({ slug: S.uni.slug });
    else if (a === "back") goBack();
    else if (a === "uni-all") { S.uniAll = true; renderUni({ slug: S.uni.slug }); }
    else if (a === "open-dates") openDates();
    else if (a === "open-calc") go("profile", { anchor: "calc" });
    else if (a === "calc") runCalc();
    else if (a === "open-profile") openProfileInBot();
    else if (a === "toggle-rem") toggleReminders(el);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && e.target.id === "c-score") runCalc();
    if (e.key === "Escape") closeSheet();
  });

  // ---------------------------------------------------------------- запуск
  async function start() {
    if (tg) {
      tg.ready();
      tg.expand();
      try { tg.setHeaderColor("#f7f6fc"); tg.setBackgroundColor("#f7f6fc"); tg.setBottomBarColor && tg.setBottomBarColor("#ffffff"); } catch (e) { /* старый клиент */ }
      if (tg.BackButton) tg.BackButton.onClick(() => { if ($(".sheet")) closeSheet(); else goBack(); });
    }
    try {
      const [boot, favs] = await Promise.all([api("api/bootstrap"), loadFavs()]);
      S.lang = boot.lang; S.boot = boot; S.favs = favs;
      go("home");
    } catch (e) {
      $("#view").innerHTML = errorHtml("restart");
      document.addEventListener("click", (ev) => { if (ev.target.closest('[data-action="restart"]')) location.reload(); }, { once: true });
    }
  }
  start();
})();
