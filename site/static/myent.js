/* Pro4U: «Мой ЕНТ» — дата и время теста хранятся только в этом браузере, отсчёт считается на странице. */
(function () {
  "use strict";
  var KEY = "pro4u_my_ent";
  var $ = function (id) { return document.getElementById(id); };
  var MONTHS = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(" ");
  var timer = null;

  function load() { try { return JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { return null; } }
  function store(v) { try { if (v) localStorage.setItem(KEY, JSON.stringify(v)); else localStorage.removeItem(KEY); } catch (e) { /* ignore */ } }
  function fmt(iso) { var p = iso.split("-"); return +p[2] + " " + MONTHS[+p[1] - 1]; }

  function sessionNote(date) {
    var S = window.ENT_SESSIONS || {};
    for (var k in S) {
      if (date >= S[k].ts && date <= S[k].te) return "Эта дата попадает в окно «" + S[k].name + "»: " + fmt(S[k].ts) + " – " + fmt(S[k].te) + ".";
    }
    return "Эта дата не попадает ни в одно окно основных сессий. Проверьте её в билете или на сайте НЦТ.";
  }

  function render() {
    var v = load(), out = $("ent-out");
    if (timer) { clearInterval(timer); timer = null; }
    if (!v || !v.date) { out.hidden = true; return; }
    var target = new Date(v.date + "T" + (v.time || "09:00") + ":00");
    out.hidden = false;
    $("ent-line").textContent = "ЕНТ: " + fmt(v.date) + " " + v.date.slice(0, 4) + ", " + (v.time || "09:00") + (v.place ? " · " + v.place : "");
    var msg = $("ent-msg"); msg.hidden = false; msg.textContent = sessionNote(v.date);
    function tick() {
      var ms = target - new Date();
      if (ms <= 0) { $("c-d").textContent = "0"; $("c-h").textContent = "0"; $("c-m").textContent = "0"; return; }
      var mins = Math.floor(ms / 60000);
      $("c-d").textContent = Math.floor(mins / 1440);
      $("c-h").textContent = Math.floor(mins % 1440 / 60);
      $("c-m").textContent = mins % 60;
    }
    tick(); timer = setInterval(tick, 30000);
    var p = function (n) { return (n < 10 ? "0" : "") + n; };
    var end = new Date(target.getTime() + 4 * 3600000);
    var f = function (d) { return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + "T" + p(d.getHours()) + p(d.getMinutes()) + "00"; };
    var ics = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Pro4U//ENT//RU\r\nBEGIN:VEVENT\r\nUID:ent-" + v.date + "@pro4u\r\nDTSTAMP:" +
      f(new Date()) + "\r\nDTSTART:" + f(target) + "\r\nDTEND:" + f(end) + "\r\nSUMMARY:ЕНТ\r\nLOCATION:" + (v.place || "").replace(/[,;\\]/g, " ") +
      "\r\nBEGIN:VALARM\r\nTRIGGER:-P1D\r\nACTION:DISPLAY\r\nDESCRIPTION:ЕНТ завтра\r\nEND:VALARM\r\nEND:VEVENT\r\nEND:VCALENDAR";
    var tg = $("ent-tg");
    if (tg) tg.href = tg.getAttribute("data-tg") + v.date + "_" + (v.time || "09:00").replace(":", "");
    var a = $("ent-ics");
    a.href = "data:text/calendar;charset=utf-8," + encodeURIComponent(ics);
    a.setAttribute("download", "ent.ics");
  }

  var v0 = load();
  if (v0) { $("ent-date").value = v0.date || ""; $("ent-time").value = v0.time === "14:00" ? "14:00" : "09:00"; $("ent-place").value = v0.place || ""; }
  $("ent-save").addEventListener("click", function () {
    var d = $("ent-date").value;
    if (!d) { $("ent-date").focus(); return; }
    store({ date: d, time: $("ent-time").value || "09:00", place: $("ent-place").value.trim() });
    render();
  });
  $("ent-clear").addEventListener("click", function () {
    store(null); $("ent-date").value = ""; $("ent-place").value = ""; render();
  });
  render();
})();
