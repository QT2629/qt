/* Pro4U: поиск и фильтры на главной. Vanilla JS, без зависимостей. */
(function (root) {
  'use strict';

  var PAGE = 30;
  var PREVIEW = 5;

  /* ---------- чистая логика (тестируется в Node/jsc) ---------- */

  function normalize(s) {
    return String(s == null ? '' : s)
      .toLowerCase()
      .replace(/ё/g, 'е')
      .replace(/\s+/g, ' ')
      .trim();
  }

  /* Синонимы запроса. Ключ — слово запроса (в нижнем регистре, ё=е), значение — альтернативы: подходит ЛЮБАЯ
     (подстрока в названии вуза/программы/группы). Само слово запроса тоже остаётся вариантом.
     Чтобы добавить синоним, допишите строку: 'слово': ['вариант 1', 'вариант 2'].
     Варианты пишите в нижнем регистре; учитывайте падежи («информационной безопасности»). */
  var SYNONYMS = {
    'кибербезопасность': ['информационная безопасность', 'информационной безопасности', 'защита информации', 'cyber'],
    'кибербезопасности': ['информационная безопасность', 'информационной безопасности', 'защита информации', 'cyber'],
    'кибер': ['информационная безопасность', 'информационной безопасности', 'защита информации', 'cyber'],
    'айти': ['информационные технологии', 'информационные системы', 'программ'],
    'it': ['информационные технологии', 'информационные системы', 'программ'],
    'ит': ['информационные технологии', 'информационные системы', 'программ'],
    'юрист': ['право', 'юрисп'],
    'юриспруденция': ['право', 'юрисп'],
    'медицина': ['медицина', 'лечебное дело', 'общая медицина'],
    'врач': ['медицина', 'лечебное дело', 'общая медицина'],
    'педагог': ['подготовка учителей', 'педагог'],
    'учитель': ['подготовка учителей', 'педагог'],
    'психолог': ['психолог'],
    'экономист': ['экономика'],
    // популярные направления на главной
    'право': ['право', 'юрисп'],
    'дизайн': ['дизайн'],
    'бизнес': ['бизнес', 'менеджмент', 'маркетинг', 'финанс', 'экономик', 'учет и аудит'],
    'инженерия': ['инженер', 'инжиниринг', 'машиностро', 'строительств', 'энергетик', 'автоматиз']
  };

  // Варианты для одного слова запроса: [слово] + синонимы.
  function expand(w) {
    var alts = [w];
    var syn = Object.prototype.hasOwnProperty.call(SYNONYMS, w) ? SYNONYMS[w] : null;
    if (syn) syn.forEach(function (a) { alts.push(normalize(a)); });
    return alts;
  }

  // Короткое слово-синоним («ит», «it») ищем только целым словом: иначе «ит» находит «литература», «политология».
  function wholeWord(t, w) {
    var re = new RegExp('(^|[^0-9a-zа-яәғқңөұүһі])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^0-9a-zа-яәғқңөұүһі])');
    return re.test(t);
  }

  // Слово (с синонимами) встречается в нормализованном тексте t?
  function hit(t, w) {
    var alts = expand(w);
    var shortKey = w.length <= 3 && Object.prototype.hasOwnProperty.call(SYNONYMS, w);
    for (var i = 0; i < alts.length; i++) {
      if (i === 0 && shortKey) { if (wholeWord(t, w)) return true; continue; }
      if (t.indexOf(alts[i]) !== -1) return true;
    }
    return false;
  }

  function words(q) {
    var n = normalize(q);
    return n ? n.split(' ') : [];
  }

  // Подготовка данных: поисковые строки считаются один раз, вузы по алфавиту short.
  function prepare(data) {
    var unis = (data && data.unis ? data.unis : []).slice();
    unis.sort(function (a, b) {
      return String(a.short || '').localeCompare(String(b.short || ''), 'ru');
    });
    unis.forEach(function (u) {
      u._t = normalize([u.short, u.name, u.city, (u.alt || []).join(' ')].join(' '));
      u._names = [u.short, u.name].concat(u.alt || []).map(normalize);
      (u.programs || []).forEach(function (p) {
        p._t = normalize([p.name, p.code, p.gop_name].join(' '));
      });
    });
    return unis;
  }

  // state: {q, city, ent, gop, special}
  // Возвращает {items: [{uni, progs, listed}], programs: M}
  function filterUnis(unis, state) {
    var ws = words(state.q);
    // направлений можно выбрать несколько: state.gop — коды групп через запятую («B057,B058»)
    var gopSet = state.gop ? String(state.gop).split(',').filter(Boolean) : [];
    var progFilter = !!(state.ent || gopSet.length);
    var items = [];
    var total = 0;
    unis.forEach(function (u) {
      if (state.city && u.city !== state.city) return;
      if (state.special && !u.special) return;
      var uniWords = ws.filter(function (w) { return hit(u._t, w); });
      var restWords = ws.filter(function (w) { return !hit(u._t, w); });
      var progs = (u.programs || []).filter(function (p) {
        if (state.ent && p.ent !== state.ent) return false;
        if (gopSet.length && gopSet.indexOf(p.gop) === -1) return false;
        for (var i = 0; i < restWords.length; i++) {
          if (!hit(p._t, restWords[i])) return false;
        }
        return true;
      });
      // Слово запроса совпало и с названием вуза («Almaty Management University» на «менеджмент»): всё равно
      // перечисляем программы, где оно тоже есть, — иначе у такого вуза видно только «26 программ» без единой.
      var byName = false;
      if (ws.length && !progFilter && !restWords.length) {
        var named = (u.programs || []).filter(function (p) {
          return ws.every(function (w) { return hit(p._t, w); });
        });
        if (named.length) { progs = named; byName = true; }
      }
      if (progs.length === 0) {
        // вуз без подходящих программ показываем, только если фильтры по программам не заданы
        // и запрос целиком совпал с самим вузом
        if (progFilter || restWords.length) return;
        if (ws.length && uniWords.length !== ws.length) return;
      }
      // программы перечисляем, если запрос/фильтр что-то сужает на уровне программ
      var listed = progFilter || restWords.length > 0 || byName;
      items.push({ uni: u, progs: progs, listed: listed });
      total += progs.length;
    });
    if (ws.length) {
      var qn = ws.join(' ');
      var score = function (u) {
        var best = 0;
        (u._names || []).forEach(function (n) {
          if (n === qn) best = Math.max(best, 4);
          else if (n.indexOf(qn) === 0) best = Math.max(best, 3);
          else if (n.indexOf(' ' + qn) !== -1) best = Math.max(best, 2);
          else if (n.indexOf(qn) !== -1) best = Math.max(best, 1);
        });
        return best;
      };
      items.forEach(function (it) { it.score = score(it.uni); });
      items.sort(function (a, b) { return b.score - a.score; });  // сначала вузы, чьё название совпало с запросом
    }
    return { items: items, programs: total };
  }

  function plural(n, one, few, many) {
    var m10 = n % 10, m100 = n % 100;
    if (m10 === 1 && m100 !== 11) return one;
    if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return few;
    return many;
  }

  function options(unis) {
    var cities = {}, ents = {}, gops = {};
    unis.forEach(function (u) {
      if (u.city) cities[u.city] = 1;
      (u.programs || []).forEach(function (p) {
        if (p.ent) ents[p.ent] = (ents[p.ent] || 0) + 1;
        if (p.gop) gops[p.gop] = p.gop_name || '';
      });
    });
    var cmp = function (a, b) { return a.localeCompare(b, 'ru'); };
    return {
      cities: Object.keys(cities).sort(cmp),
      // самые частые пары предметов — первыми (а не по алфавиту)
      ents: Object.keys(ents).sort(function (a, b) { return ents[b] - ents[a] || cmp(a, b); }),
      gops: Object.keys(gops).sort().map(function (g) {
        return { value: g, label: gops[g] ? g + ' — ' + gops[g] : g };
      })
    };
  }

  function parseSearch(search) {
    var st = { q: '', city: '', ent: '', gop: '', special: false };
    String(search || '').replace(/^\?/, '').split('&').forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf('=');
      var k = i < 0 ? kv : kv.slice(0, i);
      var v = i < 0 ? '' : kv.slice(i + 1);
      try { v = decodeURIComponent(v.replace(/\+/g, ' ')); } catch (e) { return; }
      if (k === 'q' || k === 'city' || k === 'ent' || k === 'gop') st[k] = v;
      else if (k === 'special') st.special = v === '1';
    });
    return st;
  }

  function buildSearch(st) {
    var parts = [];
    ['q', 'city', 'ent', 'gop'].forEach(function (k) {
      if (st[k]) parts.push(k + '=' + encodeURIComponent(st[k]));
    });
    if (st.special) parts.push('special=1');
    return parts.length ? '?' + parts.join('&') : '';
  }

  var api = {
    normalize: normalize, words: words, expand: expand, hit: hit, SYNONYMS: SYNONYMS, prepare: prepare, filterUnis: filterUnis,
    plural: plural, options: options, parseSearch: parseSearch, buildSearch: buildSearch
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;

  /* ---------- интерфейс (только в браузере) ---------- */

  if (typeof document === 'undefined') return;

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var ICONS = {
    search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    sliders: '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    it: '<path d="m8 7-5 5 5 5M16 7l5 5-5 5"/>',
    med: '<path d="M10 3h4v7h7v4h-7v7h-4v-7H3v-4h7z"/>',
    law: '<path d="M12 3v18M8 21h8M5 7h14M5 7l-3 6a3 3 0 0 0 6 0zM19 7l-3 6a3 3 0 0 0 6 0z"/>',
    design: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    business: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
    eng: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.9 4.9 7 7M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1"/>'
  };
  // Популярные направления: кнопка подставляет слово в поиск (синонимы — в SYNONYMS выше).
  var DIRECTIONS = [['it', 'IT'], ['med', 'Медицина'], ['law', 'Право'], ['design', 'Дизайн'],
                    ['business', 'Бизнес'], ['eng', 'Инженерия']];

  function icon(name, cls) {
    var s = document.createElementNS(SVG_NS, 'svg');
    s.setAttribute('class', 'i' + (cls ? ' ' + cls : ''));
    s.setAttribute('viewBox', '0 0 24 24');
    s.setAttribute('aria-hidden', 'true');
    s.setAttribute('focusable', 'false');
    s.innerHTML = ICONS[name];
    return s;
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function field(labelText, control, id) {
    var wrap = el('div', 'srch-field');
    var lab = el('label', 'srch-label', labelText);
    control.id = id;
    lab.htmlFor = id;
    wrap.appendChild(lab);
    wrap.appendChild(control);
    return wrap;
  }

  function money(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' ₸'; }

  function init() {
    var rootEl = document.getElementById('search-root');
    if (!rootEl) return;
    var url;
    try { url = new URL('data/index.json', document.baseURI); } catch (e) { return; }

    fetch(url.href)
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        if (!data || !Array.isArray(data.unis)) throw new Error('bad data');
        start(rootEl, data);
      })
      .catch(function () { /* статический список остаётся как есть */ });
  }

  function start(rootEl, data) {
    var unis = prepare(data);
    unis.forEach(function (u) {
      var prices = (u.programs || []).map(function (p) { return p.price; }).filter(function (x) { return x; });
      u._price = prices.length ? Math.min.apply(null, prices) : null;
    });
    var opt = options(unis);
    var state = parseSearch(location.search);
    var shown = PAGE;
    var lastResult = null;

    var form = el('form', 'srch-form');
    form.setAttribute('role', 'search');
    form.addEventListener('submit', function (e) { e.preventDefault(); q.blur(); });

    // Строка поиска + кнопка фильтров
    var q = el('input', 'srch-input');
    q.type = 'search';
    q.id = 'srch-q';
    q.placeholder = 'Вуз, город или специальность';
    q.autocomplete = 'off';
    q.setAttribute('enterkeyhint', 'search');
    q.setAttribute('aria-label', 'Поиск университета');
    var box = el('label', 'srch-box');
    box.htmlFor = 'srch-q';
    box.appendChild(icon('search'));
    box.appendChild(q);
    var clear = el('button', 'srch-clear');
    clear.type = 'button';
    clear.setAttribute('aria-label', 'Очистить поиск');
    clear.appendChild(icon('x', 'sm'));
    box.appendChild(clear);

    var filterBtn = el('button', 'srch-filter-btn');
    filterBtn.type = 'button';
    filterBtn.setAttribute('aria-label', 'Фильтры');
    filterBtn.setAttribute('aria-controls', 'srch-panel');
    filterBtn.appendChild(icon('sliders'));
    var badge = el('span', 'srch-filter-badge');
    filterBtn.appendChild(badge);

    var row = el('div', 'srch-row');
    row.appendChild(box);
    row.appendChild(filterBtn);

    function select(first, items) {
      var s = el('select', 'srch-select');
      var o = el('option', null, first);
      o.value = '';
      s.appendChild(o);
      items.forEach(function (it) {
        var op = el('option', null, typeof it === 'string' ? it : it.label);
        op.value = typeof it === 'string' ? it : it.value;
        s.appendChild(op);
      });
      return s;
    }
    var city = select('Все города', opt.cities);
    var ent = select('Любые предметы', opt.ents);

    var spec = el('input');
    spec.type = 'checkbox';
    spec.id = 'srch-special';
    var specWrap = el('div', 'srch-check');
    var specLab = el('label', null, ' Только особый порядок поступления');
    specLab.htmlFor = 'srch-special';
    specLab.insertBefore(spec, specLab.firstChild);
    specWrap.appendChild(specLab);

    var reset = el('button', 'srch-btn srch-btn-ghost', 'Сбросить');
    reset.type = 'button';

    var filters = el('div', 'srch-filters');
    filters.appendChild(field('Город', city, 'srch-city'));
    filters.appendChild(field('Предметы ЕНТ', ent, 'srch-ent'));

    var gopChips = el('div', 'srch-gopchips');
    gopChips.hidden = true;
    var actions = el('div', 'srch-actions');
    actions.appendChild(specWrap);
    actions.appendChild(reset);

    var panel = el('div', 'srch-panel');
    panel.id = 'srch-panel';
    panel.hidden = true;
    panel.appendChild(filters);
    panel.appendChild(gopChips);
    panel.appendChild(actions);

    // Популярные направления
    var dirs = el('section', 'srch-dirs');
    dirs.appendChild(el('h2', 'srch-h', 'Популярные направления'));
    var chips = el('div', 'srch-chips');
    DIRECTIONS.forEach(function (d) {
      var b = el('button', 'srch-chip');
      b.type = 'button';
      b.dataset.word = d[1];
      b.appendChild(icon(d[0], 'sm'));
      b.appendChild(document.createTextNode(d[1]));
      b.addEventListener('click', function () {
        q.value = normalize(q.value) === normalize(d[1]) ? '' : d[1];
        update();
      });
      chips.appendChild(b);
    });
    dirs.appendChild(chips);

    form.appendChild(row);
    form.appendChild(panel);
    form.appendChild(dirs);

    // Результаты — отдельным блоком (на главной он стоит под блоком сроков)
    var resultsEl = document.getElementById('search-results') || rootEl;
    var head = el('div', 'srch-head');
    head.appendChild(el('h2', 'srch-h', 'Вузы'));
    var counter = el('p', 'srch-count');
    counter.setAttribute('role', 'status');
    counter.setAttribute('aria-live', 'polite');
    head.appendChild(counter);
    var list = el('div', 'srch-list');
    var moreWrap = el('div', 'srch-more');
    var showMore = el('button', 'srch-btn srch-btn-ghost', 'Показать ещё');
    showMore.type = 'button';
    moreWrap.appendChild(showMore);

    rootEl.textContent = '';
    rootEl.appendChild(form);
    if (resultsEl !== rootEl) resultsEl.textContent = '';
    resultsEl.appendChild(head);
    resultsEl.appendChild(list);
    resultsEl.appendChild(moreWrap);

    // восстановление состояния из адреса (значения вне списков игнорируются)
    q.value = state.q;
    city.value = state.city; if (city.value !== state.city) state.city = '';
    ent.value = state.ent; if (ent.value !== state.ent) state.ent = '';
    var knownGop = {};
    opt.gops.forEach(function (g) { knownGop[g.value] = 1; });
    var gopSel = String(state.gop || '').split(',').filter(function (g) { return knownGop[g]; });  // выбранные направления
    var gopAll = false;  // показывать все направления или только самые крупные
    state.gop = gopSel.join(',');
    spec.checked = state.special;
    if (state.city || state.ent || state.gop || state.special) panel.hidden = false;

    function setPanel(open) {
      panel.hidden = !open;
      filterBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    filterBtn.addEventListener('click', function () { setPanel(panel.hidden); });
    setPanel(!panel.hidden);

    function programLink(p) {
      var li = el('li', 'srch-prog');
      var a = el('a', null, p.name || p.code);
      a.href = p.url;
      li.appendChild(a);
      if (p.gop) li.appendChild(el('span', 'srch-prog-gop', ' ' + p.gop));
      return li;
    }

    function card(item) {
      var u = item.uni;
      var c = el('article', 'srch-card');
      var main = el('div', 'srch-main');
      var h = el('h3', 'srch-title');
      var a = el('a', 'srch-link', u.short || u.name);
      a.href = u.url;
      h.appendChild(a);
      main.appendChild(h);
      if (u.name && u.name !== u.short) main.appendChild(el('p', 'srch-name', u.name));
      if (state.q && u.alt && u.alt.length) {
        var qn = normalize(state.q);
        var m = u.alt.filter(function (x) { return x.indexOf(qn) !== -1; })[0];
        if (m) main.appendChild(el('p', 'srch-also', 'Также: ' + m));
      }
      if (u.city) {
        var cityP = el('p', 'srch-city');
        cityP.appendChild(icon('pin', 'sm'));
        cityP.appendChild(document.createTextNode(u.city));
        main.appendChild(cityP);
      }
      var meta = el('p', 'srch-meta');
      var n = item.progs.length;
      meta.appendChild(el('span', null, (item.listed ? 'подходит: ' + n : n + ' ' + plural(n, 'программа', 'программы', 'программ'))));
      if (u._price) meta.appendChild(el('span', null, 'от ' + money(u._price) + ' в год'));
      if (u.special) meta.appendChild(el('span', 'srch-badge', 'особый приём'));
      main.appendChild(meta);
      if (item.listed && n) {
        var ul = el('ul', 'srch-progs');
        item.progs.forEach(function (p, i) {
          var li = programLink(p);
          if (i >= PREVIEW) li.hidden = true;   // остальные раскрываются кнопкой «Показать все»
          ul.appendChild(li);
        });
        if (n > PREVIEW) {
          var mli = el('li', 'srch-prog-more');
          var mb = el('button', 'srch-linkbtn', 'Показать все ' + n);
          mb.type = 'button';
          mb.setAttribute('aria-expanded', 'false');
          mb.addEventListener('click', function () {
            var open = mb.getAttribute('aria-expanded') === 'true';
            ul.querySelectorAll('.srch-prog').forEach(function (li, i) { if (i >= PREVIEW) li.hidden = open; });
            mb.setAttribute('aria-expanded', open ? 'false' : 'true');
            mb.textContent = open ? 'Показать все ' + n : 'Свернуть';
          });
          mli.appendChild(mb);
          ul.appendChild(mli);
        }
        main.appendChild(ul);
      }
      c.appendChild(main);
      // «В избранное»: кнопка видна после входа через Telegram (её показывает auth.js)
      var fav = el('button', 'fav-btn fav-heart');
      fav.type = 'button';
      fav.hidden = true;
      fav.dataset.kind = 'university';
      fav.dataset.slug = String(u.url || '').replace(/^vuz\//, '').replace(/\/$/, '');
      fav.setAttribute('aria-label', 'В избранное');
      fav.appendChild(icon('heart'));
      c.appendChild(fav);
      return c;
    }

    function renderList(append) {
      if (!append) list.textContent = '';
      var items = lastResult.items;
      var from = append ? list.childNodes.length : 0;
      var frag = document.createDocumentFragment();
      for (var i = from; i < Math.min(shown, items.length); i++) frag.appendChild(card(items[i]));
      list.appendChild(frag);
      var left = items.length - list.childNodes.length;
      moreWrap.hidden = left <= 0;
      showMore.textContent = 'Показать ещё (' + left + ')';
      if (!items.length && !append) {
        list.appendChild(el('p', 'srch-empty', 'Ничего не найдено. Попробуйте короче: часть названия, сокращение (КБТУ), город или специальность. Или сбросьте фильтры.'));
      }
      if (window.Pro4UFav) window.Pro4UFav.paint(list);
    }

    // Каскад фильтров: выбор предметов ЕНТ сужает список групп программ (и наоборот), с числом программ.
    function fill(sel, first, items, cur) {
      sel.textContent = '';
      var o0 = el('option', null, first); o0.value = ''; sel.appendChild(o0);
      items.forEach(function (it) { var o = el('option', null, it.label); o.value = it.value; sel.appendChild(o); });
      sel.value = cur;
      if (sel.value !== cur) sel.value = '';
    }

    function refreshOptions() {
      var curE = ent.value, curC = city.value, sp = spec.checked;
      var gc = {}, ec = {};
      unis.forEach(function (u) {
        if (curC && u.city !== curC) return;
        if (sp && !u.special) return;
        (u.programs || []).forEach(function (p) {
          if (p.gop && (!curE || p.ent === curE)) gc[p.gop] = (gc[p.gop] || 0) + 1;
          if (p.ent && (!gopSel.length || gopSel.indexOf(p.gop) !== -1)) ec[p.ent] = (ec[p.ent] || 0) + 1;
        });
      });
      // выбранные направления, которых нет при нынешнем городе и предметах, снимаем
      gopSel = gopSel.filter(function (g) { return gc[g]; });
      var gl = opt.gops.filter(function (g) { return gc[g.value]; });
      fill(ent, 'Любые предметы', opt.ents.filter(function (e) { return ec[e]; })
        .map(function (e) { return { value: e, label: e + ' (' + ec[e] + ')' }; }), curE);
      gopChips.textContent = '';
      if (!gl.length) { gopChips.hidden = true; return; }
      gopChips.hidden = false;
      gopChips.appendChild(el('p', 'srch-gopchips-title', (ent.value
        ? 'Подходит по этим предметам — выберите направления (можно несколько):'
        : 'Направления — можно выбрать несколько:')));
      // сначала выбранные, потом самые крупные по числу программ
      var sorted = gl.slice().sort(function (a, b) {
        var sa = gopSel.indexOf(a.value) !== -1 ? 0 : 1, sb = gopSel.indexOf(b.value) !== -1 ? 0 : 1;
        return sa - sb || gc[b.value] - gc[a.value] || (a.value < b.value ? -1 : 1);
      });
      var LIMIT = 12;
      var visible = gopAll ? sorted : sorted.filter(function (g, i) { return i < LIMIT || gopSel.indexOf(g.value) !== -1; });
      var r = el('div', 'srch-gopchips-row');
      visible.forEach(function (g) {
        var on = gopSel.indexOf(g.value) !== -1;
        var b = el('button', 'srch-gopchip' + (on ? ' is-on' : ''), g.label + ' · ' + gc[g.value]);
        b.type = 'button';
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        b.addEventListener('click', function () {
          var i = gopSel.indexOf(g.value);
          if (i === -1) gopSel.push(g.value); else gopSel.splice(i, 1);
          update();
        });
        r.appendChild(b);
      });
      gopChips.appendChild(r);
      var tools = el('div', 'srch-gopchips-tools');
      if (sorted.length > LIMIT) {
        var tg = el('button', 'srch-linkbtn', gopAll ? 'Свернуть список' : 'Показать все направления (' + sorted.length + ')');
        tg.type = 'button';
        tg.addEventListener('click', function () { gopAll = !gopAll; refreshOptions(); });
        tools.appendChild(tg);
      }
      if (gopSel.length) {
        var cl = el('button', 'srch-linkbtn', 'Снять выбор (' + gopSel.length + ')');
        cl.type = 'button';
        cl.addEventListener('click', function () { gopSel = []; update(); });
        tools.appendChild(cl);
      }
      if (tools.childNodes.length) gopChips.appendChild(tools);
    }

    function update() {
      refreshOptions();
      state.q = q.value;
      state.city = city.value;
      state.ent = ent.value;
      state.gop = gopSel.join(',');
      state.special = spec.checked;
      try {
        history.replaceState(null, '', location.pathname + buildSearch(state) + location.hash);
      } catch (e) { /* ignore */ }
      var nf = (state.city ? 1 : 0) + (state.ent ? 1 : 0) + (state.gop ? 1 : 0) + (state.special ? 1 : 0);
      badge.textContent = nf ? String(nf) : '';
      badge.hidden = !nf;
      filterBtn.classList.toggle('is-on', nf > 0);
      clear.hidden = !q.value;
      var qn = normalize(q.value);
      chips.querySelectorAll('.srch-chip').forEach(function (b) {
        var on = qn === normalize(b.dataset.word);
        b.classList.toggle('is-on', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      shown = PAGE;
      lastResult = filterUnis(unis, state);
      var nu = lastResult.items.length, np = lastResult.programs;
      counter.textContent = nu + ' ' + plural(nu, 'вуз', 'вуза', 'вузов') +
        ' · ' + np + ' ' + plural(np, 'программа', 'программы', 'программ');
      renderList(false);
    }

    var timer = null;
    q.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(update, 150);
    });
    clear.addEventListener('click', function () { q.value = ''; update(); q.focus(); });
    [city, ent, spec].forEach(function (c) { c.addEventListener('change', update); });
    showMore.addEventListener('click', function () {
      var before = list.childNodes.length;
      shown += PAGE;
      renderList(true);
      var first = list.childNodes[before];
      var link = first && first.querySelector('a');
      if (link) link.focus();
    });
    reset.addEventListener('click', function () {
      q.value = ''; city.value = ''; ent.value = ''; gopSel = []; spec.checked = false;
      update();
    });

    update();
    var stat = document.getElementById('static-list');
    if (stat) stat.hidden = true, stat.style.display = 'none';
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})(typeof window !== 'undefined' ? window : this);
