/* Pro4U: кнопка «Спросить в Telegram-боте».
   Внутри Telegram (Mini App) открываем чат с ботом и закрываем сайт, чтобы человек сразу оказался в боте.
   В обычном браузере ссылка открывает приложение Telegram в этой же вкладке. */
(function () {
  "use strict";
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a.tg-ask");
    if (!a) return;
    var tg = window.Telegram && window.Telegram.WebApp;
    if (!tg || !tg.initData || typeof tg.openTelegramLink !== "function") return;  // обычный переход по ссылке
    e.preventDefault();
    tg.openTelegramLink(a.href);
    setTimeout(function () { try { tg.close(); } catch (x) { /* ignore */ } }, 400);
  });
})();
