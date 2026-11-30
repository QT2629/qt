/* Pro4U: главная — ближайший срок подачи заявления на ЕНТ и сколько дней осталось.
   Сайт собирается заранее, поэтому дни считаем здесь, по сегодняшней дате (график — из ent_schedule.json). */
(function () {
  "use strict";
  var MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];

  function parse(iso) { var p = iso.split("-"); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function dm(iso) { var d = parse(iso); return d.getDate() + " " + MONTHS[d.getMonth()]; }
  function dmShort(iso) { var d = parse(iso); return d.getDate() + " " + MONTHS[d.getMonth()].slice(0, 3); }
  function range(a, b) {
    if (!b) return "с " + dm(a);
    return a.slice(0, 7) === b.slice(0, 7) ? parse(a).getDate() + "–" + dm(b) : dm(a) + " – " + dm(b);
  }
  function days(n) {
    var a = n % 10, b = n % 100;
    var w = a === 1 && b !== 11 ? "день" : (a >= 2 && a <= 4 && (b < 12 || b > 14) ? "дня" : "дней");
    return n + " " + w;
  }
  function set(id, text) { var e = document.getElementById(id); if (e) e.textContent = text; }

  function start() {
    var box = document.getElementById("deadline");
    if (!box) return;
    var sessions;
    try { sessions = JSON.parse(box.getAttribute("data-sessions") || "[]"); } catch (e) { return; }
    var now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var best = null;
    sessions.forEach(function (s) {
      var end = parse(s.reg_end || s.reg_start);
      if (end < today) return;
      if (!best || s.reg_start < best.reg_start) best = s;
    });
    if (!best) { box.hidden = true; return; }
    var startD = parse(best.reg_start), endD = best.reg_end ? parse(best.reg_end) : null;
    var DAY = 86400000, when, stat, statHint;
    if (today < startD) {
      var n = Math.round((startD - today) / DAY);
      when = "начнётся через " + days(n);
      stat = dmShort(best.reg_start); statHint = "через " + days(n);
    } else if (endD) {
      var left = Math.round((endD - today) / DAY);
      when = left === 0 ? "сегодня последний день" : "осталось " + days(left);
      stat = dmShort(best.reg_end); statHint = left === 0 ? "последний день" : "до конца — " + days(left);
    } else {
      when = "приём идёт"; stat = dmShort(best.reg_start); statHint = "приём идёт";
    }
    set("dl-title", best.name + ": приём заявлений");
    set("dl-range", range(best.reg_start, best.reg_end));
    set("dl-days", " · " + when);
    set("dl-stat", stat);
    set("dl-stat-hint", statHint);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
