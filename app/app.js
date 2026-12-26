/* امتى امتحاني — عدّاد امتحانات الترم الأول ٢٠٢٧.
   البيانات من /app/data.json، وهي نفس أرقام /dates/ — مفيش تاريخ بيتحسب هنا. */
(function () {
  'use strict';

  var AR = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];
  var MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var DAYS = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
  var TZ = 'Africa/Cairo';
  var DATA = null, state = { g: null, v: null }, timer = null, deferred = null;

  function arNum(n) { return String(n).replace(/[0-9]/g, function (d) { return AR[+d]; }); }
  function arCount(n, one, two, few, many) {
    var w;
    if (n === 1) w = one; else if (n === 2) w = two || few;
    else if (n >= 3 && n <= 10) w = few; else w = many || one;
    return arNum(n) + ' ' + w;
  }
  function $(sel) { return document.querySelector(sel); }
  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }
  function toast(msg) {
    var t = $('#toast');
    if (!t) { t = el('div', 'toast'); t.id = 'toast'; document.body.appendChild(t); }
    t.textContent = msg; t.setAttribute('data-on', '1');
    clearTimeout(t._h); t._h = setTimeout(function () { t.removeAttribute('data-on'); }, 2600);
  }

  /* ---------- تواريخ ---------- */
  function parts(ts) {
    var f = new Intl.DateTimeFormat('en-GB', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false });
    var o = {};
    f.formatToParts(new Date(ts)).forEach(function (p) { o[p.type] = p.value; });
    return { y: +o.year, m: +o.month, d: +o.day, H: +o.hour % 24, M: +o.minute, S: +o.second };
  }
  function naive(ts) { var p = parts(ts); return Date.UTC(p.y, p.m - 1, p.d, p.H, p.M, p.S); }
  function isoOf(p) { return p.y + '-' + ('0' + p.m).slice(-2) + '-' + ('0' + p.d).slice(-2); }
  function parseISO(s) { var a = String(s).split('-'); return { y: +a[0], m: +a[1], d: +a[2] }; }
  function parseHM(s) {
    var m = String(s || '').match(/(\d{1,2})\s*:\s*(\d{2})/);
    return m ? { H: +m[1], M: +m[2] } : null;
  }
  function fmtDate(iso, withYear) {
    var p = parseISO(iso);
    var wd = new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay();
    return DAYS[wd] + ' ' + p.d + ' ' + MONTHS[p.m - 1] + (withYear ? ' ' + p.y : '');
  }
  function fmtShort(iso) { var p = parseISO(iso); return p.d + ' ' + MONTHS[p.m - 1]; }
  function fmtRange(a, b) {
    if (!b || a === b) return fmtShort(a);
    var pa = parseISO(a), pb = parseISO(b);
    if (pa.m === pb.m) return pa.d + ' – ' + pb.d + ' ' + MONTHS[pb.m - 1];
    return fmtShort(a) + ' – ' + fmtShort(b);
  }

  /* ---------- حالة ---------- */
  function save() {
    try {
      localStorage.setItem('emt_app', JSON.stringify(state));
      var u = new URL(location.href);
      if (state.g && state.v) { u.searchParams.set('g', state.g); u.searchParams.set('v', state.v); }
      history.replaceState(null, '', u.toString());
    } catch (e) { }
  }
  function restore() {
    try {
      var s = JSON.parse(localStorage.getItem('emt_app') || 'null');
      if (s && s.g && s.v) state = s;
    } catch (e) { }
    var u = new URL(location.href);
    if (u.searchParams.get('g')) state.g = u.searchParams.get('g');
    if (u.searchParams.get('v')) state.v = u.searchParams.get('v');
  }

  /* ---------- بناء الواجهة ---------- */
  function buildPickers() {
    var box = $('#grades'); box.innerHTML = '';
    var stages = {};
    DATA.grades.forEach(function (g) { (stages[g.stage] = stages[g.stage] || []).push(g); });
    Object.keys(stages).forEach(function (st) {
      var row = el('div', 'chips__row');
      row.appendChild(el('span', 'chip chip--stage', st));
      stages[st].forEach(function (g) {
        var b = el('button', 'chip', g.label);
        b.type = 'button'; b.dataset.g = g.id;
        b.setAttribute('aria-pressed', state.g === g.id ? 'true' : 'false');
        b.addEventListener('click', function () {
          state.g = g.id; buildPickers(); save(); render();
        });
        row.appendChild(b);
      });
      box.appendChild(row);
    });

    var sel = $('#gov');
    if (!sel.options.length) {
      var ph = document.createElement('option');
      ph.value = ''; ph.textContent = '— اختار محافظتك —';
      sel.appendChild(ph);
      DATA.govs.forEach(function (v) {
        var o = document.createElement('option');
        o.value = v.id;
        o.textContent = v.name + (v.cls === 'waiting' ? ' — لسه ما أعلنتش' : '');
        sel.appendChild(o);
      });
      sel.addEventListener('change', function () { state.v = sel.value; save(); render(); });
    }
    sel.value = state.v || '';
  }

  function badgeClass(cls) { return 'badge badge--' + (cls || 'waiting'); }

  function render() {
    var res = $('#result'), sess = $('#sessions');
    res.hidden = true; sess.hidden = true;
    if (timer) { clearInterval(timer); timer = null; }
    $('#gov-hint').textContent = state.v ? '' : 'اختار محافظتك الأول.';
    if (!state.g || !state.v) return;

    var grade = DATA.grades.filter(function (g) { return g.id === state.g; })[0];
    var gov = DATA.govs.filter(function (v) { return v.id === state.v; })[0];
    var e = DATA.entries[state.v + '|' + state.g];

    if (state.g === 'g3s') {
      res.hidden = false;
      res.innerHTML = '';
      var c0 = el('div', 'card card--empty');
      c0.appendChild(el('p', 'card__who', grade.label + ' · ' + gov.name));
      var p0 = el('p'); p0.style.margin = '.4rem 0';
      p0.innerHTML = '<b>الثالث الثانوي مش من صفوف النقل</b> — مفيش جدول ترم أول موحّد ليه، وامتحاناته النهائية في يونيو والوزارة بتعلن جدولها قبلها.';
      c0.appendChild(p0);
      var a0 = el('a', 'btn btn--ghost', 'مواعيد كل الصفوف');
      a0.href = '/dates/';
      c0.appendChild(a0);
      res.appendChild(c0);
      return;
    }

    res.hidden = false; res.innerHTML = '';
    var card = el('div', 'card');
    card.appendChild(el('p', 'card__who', grade.label + ' · ' + gov.name));

    if (!e) {
      card.className = 'card card--empty';
      var empty = el('div', 'cd');
      empty.appendChild(el('p', 'cd__sub', gov.cls === 'waiting'
        ? 'محافظة ' + gov.name + ' لسه ما أعلنتش جداول الترم الأول.'
        : 'مفيش جدول بأرقام لمحافظة ' + gov.name + ' في مصدرنا للصف ده.'));
      card.appendChild(empty);
      card.appendChild(el('span', badgeClass(gov.cls), clsLabel(gov.cls)));
      var note = el('p', 'card__src');
      note.innerHTML = 'اللي عندنا عن ' + gov.name + ' على صفحة المواعيد: ' +
        '<a href="/dates/#' + gov.id + '">قسم المحافظة</a>. مش بنكتب تاريخ من عندنا.';
      card.appendChild(note);
      res.appendChild(card);
      return;
    }

    // العدّاد
    var target = null, known = false, subj = e.subject || null;
    if (e.sessions && e.sessions.length) {
      var s0 = e.sessions[0];
      var hm = parseHM(s0.from);
      target = targetTs(s0.d, hm);
      known = !!hm;
      subj = s0.s || subj;
    } else if (e.first) {
      target = targetTs(e.first, null);
    }

    var cd = el('div', 'cd');
    var line = el('div', 'cd__line');
    var numEl = el('span', 'cd__num'), unitEl = el('span', 'cd__unit'), smEl = el('span', 'cd__sm');
    line.appendChild(numEl); line.appendChild(unitEl); line.appendChild(smEl);
    cd.appendChild(line);
    var sub = el('p', 'cd__sub');
    sub.innerHTML = subj ? ('أول ورقة: <b>' + subj + '</b>' + (e.time ? ' · ' + e.time : '')) : 'أول يوم امتحانات';
    cd.appendChild(sub);
    if (e.first) cd.appendChild(el('p', 'cd__date', fmtDate(e.first, true)));
    card.appendChild(cd);

    card.appendChild(el('span', badgeClass(e.cls), e.badge || clsLabel(e.cls)));
    if (e.src_note && e.src_note !== (e.badge || clsLabel(e.cls))) {
      card.appendChild(el('p', 'card__src', e.src_note));
    }
    if (e.range) {
      var rg = el('p', 'card__range');
      rg.innerHTML = 'المواد الأساسية: <b>' + fmtRange(e.range.from, e.range.to) + '</b> — ' + e.range.label;
      card.appendChild(rg);
    } else if (e.last && e.last !== e.first) {
      var rg2 = el('p', 'card__range');
      rg2.innerHTML = 'آخر يوم في المصدر: <b>' + fmtDate(e.last) + '</b>';
      card.appendChild(rg2);
    }
    if (e.extras && e.extras.length) {
      var ul = el('ul', 'extras');
      ul.appendChild(el('li', null, 'مواعيد تانية قبلها أو معاها:'));
      e.extras.forEach(function (x) {
        ul.appendChild(el('li', null, x.label + ': ' + fmtRange(x.from, x.to)));
      });
      card.appendChild(ul);
    }
    if (e.note) card.appendChild(el('p', 'card__note', e.note));
    var src = el('p', 'card__src');
    src.innerHTML = (e.src ? 'المصدر: <a href="' + e.src + '" target="_blank" rel="noopener">' + hostOf(e.src) + '</a>' : 'المصدر: <a href="' + e.href + '">صفحة المواعيد</a>') +
      (e.upd ? ' · آخر تحديث: ' + e.upd : '') + ' · <a href="' + e.href + '">التفاصيل</a>';
    card.appendChild(src);

    // الأزرار
    var acts = el('div', 'actions');
    var bShare = el('button', 'btn', 'شارك النتيجة'); bShare.type = 'button';
    bShare.addEventListener('click', function () { share(grade, gov, e, subj); });
    var bIcs = el('button', 'btn btn--ghost', 'ضيف تذكير في تقويمك'); bIcs.type = 'button';
    bIcs.addEventListener('click', function () { ics(grade, gov, e, subj); });
    acts.appendChild(bShare); acts.appendChild(bIcs);
    if (deferred) {
      var bInst = el('button', 'btn btn--ghost', 'احفظ التطبيق'); bInst.type = 'button';
      bInst.addEventListener('click', function () { deferred.prompt(); deferred = null; });
      acts.appendChild(bInst);
    }
    card.appendChild(acts);
    res.appendChild(card);

    // عدّاد حي
    function paint() {
      var c = countdown(e);
      if (!c) { numEl.textContent = '—'; unitEl.textContent = ''; return; }
      if (c.known ? c.diff <= 0 : c.days <= 0) {
        cd.className = 'cd cd--past';
        numEl.textContent = 'النهاردة';
        unitEl.textContent = '';
        smEl.textContent = '';
        sub.innerHTML = 'الامتحان النهاردة — ' + (subj ? '<b>' + subj + '</b>' : 'راجع جدولك');
        return;
      }
      if (!c.known) {
        numEl.textContent = arNum(c.days);
        unitEl.textContent = c.days === 1 ? 'يوم' : (c.days === 2 ? 'يومان' : (c.days <= 10 ? 'أيام' : 'يوم'));
        smEl.textContent = '';
        return;
      }
      var days = Math.floor(c.diff / 864e5), rem = c.diff - days * 864e5;
      var hrs = Math.floor(rem / 36e5), mins = Math.floor((rem - hrs * 36e5) / 6e4);
      if (days >= 1) {
        numEl.textContent = arNum(days);
        unitEl.textContent = days === 1 ? 'يوم' : (days === 2 ? 'يومان' : (days <= 10 ? 'أيام' : 'يوم'));
        smEl.textContent = 'و ' + arNum(hrs) + ' ساعة';
      } else {
        numEl.textContent = arNum(hrs);
        unitEl.textContent = hrs === 1 ? 'ساعة' : (hrs === 2 ? 'ساعتان' : (hrs <= 10 ? 'ساعات' : 'ساعة'));
        smEl.textContent = 'و ' + arNum(mins) + ' دقيقة';
      }
    }
    paint();
    timer = setInterval(paint, 1000 * 20);
    setTimeout(paint, 1000);

    // كل المواعيد بالتفصيل
    if (e.sessions && e.sessions.length > 1) {
      sess.hidden = false; sess.innerHTML = '';
      sess.appendChild(el('h2', null, 'جدول ' + grade.label + ' — ' + gov.name));
      var ul2 = el('ul', 'sess');
      e.sessions.forEach(function (s) {
        var li = el('li');
        li.appendChild(el('b', null, s.s));
        li.appendChild(el('span', null, fmtDate(s.d) + ' · ' + s.from + (s.to ? ' – ' + s.to : '')));
        ul2.appendChild(li);
      });
      sess.appendChild(ul2);
    }

    pushNext(grade, gov, e, subj);
    if (new URL(location.href).searchParams.get('card') === '1') {
      var prev = cardCanvas(grade, gov, e, subj);
      prev.id = 'cardprev'; prev.style.maxWidth = '100%'; prev.style.height = 'auto';
      res.appendChild(prev);
    }
  }

  function clsLabel(cls, note) {
    if (cls === 'official') return 'صورة جدول رسمي اتقرأت بالعين';
    if (cls === 'statement') return 'بيان أو تغطية صحفية — مش صورة جدول';
    if (cls === 'news') return 'خبر اعتماد — من غير جدول';
    return 'المحافظة لسه ما أعلنتش';
  }
  function hostOf(u) { try { return new URL(u).host.replace(/^www\./, ''); } catch (e) { return 'المصدر'; } }

  function countdown(e) {
    if (!e || !e.first) return null;
    var hm = e.sessions && e.sessions[0] ? parseHM(e.sessions[0].from) : null;
    if (hm) return { known: true, diff: targetTs(e.first, hm) - naive(Date.now()) };
    var p = parts(Date.now()), t = parseISO(e.first);
    return { known: false, days: Math.round((Date.UTC(t.y, t.m - 1, t.d) - Date.UTC(p.y, p.m - 1, p.d)) / 864e5) };
  }

  function targetTs(iso, hm) {
    var p = parseISO(iso);
    var H = hm ? hm.H : 0, M = hm ? hm.M : 0;
    var guess = Date.UTC(p.y, p.m - 1, p.d, H, M);
    var off = naive(guess) - guess;          // فرق القاهرة عن UTC في اليوم ده
    return guess - off;
  }

  /* ---------- المشاركة ---------- */
  function shareText(grade, gov, e, subj) {
    var c = countdown(e);
    var d = c ? (c.known ? Math.max(0, Math.floor(c.diff / 864e5)) : c.days) : null;
    var head = d == null ? 'مواعيد امتحاناتي' : (d === 0 ? 'امتحاني النهاردة' : 'فاضل ' + arCount(d, 'يوم', 'يومان', 'أيام', 'يوم'));
    return head + (subj ? ' على أول ورقة (' + subj + ')' : ' على أول ورقة') +
      ' — ' + grade.label + '، ' + gov.name + '.\nاعرف عدّادك: https://emtehanaty.com/app/?g=' + grade.id + '&v=' + gov.id;
  }

  function cardCanvas(grade, gov, e, subj) {
    var W = 1080, H = 1350, c = document.createElement('canvas');
    c.width = W; c.height = H;
    var x = c.getContext('2d');
    x.direction = 'rtl'; x.textAlign = 'center';
    x.fillStyle = '#1E5B45'; x.fillRect(0, 0, W, H);
    x.fillStyle = 'rgba(255,255,255,.10)';
    x.fillRect(60, 60, W - 120, H - 120);
    x.fillStyle = '#EAF1EC';
    x.font = '600 44px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillText('امتحاناتي · امتى امتحاني', W / 2, 170);

    var cc = countdown(e);
    var d = cc ? (cc.known ? Math.max(0, Math.floor(cc.diff / 864e5)) : cc.days) : null;
    x.fillStyle = '#FFFFFF';
    x.font = '800 320px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.direction = 'ltr';                 // الأرقام تفضل بترتيبها — الاتجاه RTL بيقلبها
    x.fillText(d == null ? '?' : arNum(d), W / 2, 620);
    x.direction = 'rtl';
    x.font = '700 70px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillText(d === 1 ? 'يوم على أول ورقة' : 'يوم على أول ورقة', W / 2, 730);

    x.font = '600 56px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillText(subj ? ('أول ورقة: ' + subj) : 'أول يوم امتحانات', W / 2, 850);
    x.font = '500 46px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillStyle = '#D7E6DC';
    if (e.first) x.fillText(fmtDate(e.first, true), W / 2, 925);
    x.fillText(grade.label + ' — ' + gov.name, W / 2, 1000);

    x.fillStyle = 'rgba(255,255,255,.16)';
    x.fillRect(120, 1090, W - 240, 2);
    x.fillStyle = '#FFFFFF';
    x.font = '700 52px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillText('emtehanaty.com/app', W / 2, 1180);
    x.fillStyle = '#D7E6DC';
    x.font = '500 38px "Noto Sans Arabic", "Segoe UI", Tahoma, sans-serif';
    x.fillText('اختار صفك ومحافظتك — واعرف فاضل كام يوم', W / 2, 1245);
    return c;
  }

  function share(grade, gov, e, subj) {
    var text = shareText(grade, gov, e, subj);
    var c = cardCanvas(grade, gov, e, subj);
    c.toBlob(function (blob) {
      if (!blob) { fallback(); return; }
      var file = new File([blob], 'emtehanaty.png', { type: 'image/png' });
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file], text: text, title: 'امتى امتحاني' }).catch(function () { fallback(); });
      } else { fallback(); }
    }, 'image/png');
    function fallback() {
      var a = document.createElement('a');
      a.href = c.toDataURL('image/png'); a.download = 'emtehanaty.png'; a.click();
      if (navigator.share) navigator.share({ text: text, title: 'امتى امتحاني' }).catch(function () { copy(text); });
      else copy(text);
      toast('نزّلنا الكارت — وانسخ النص وابعته');
    }
    function copy(t) {
      if (navigator.clipboard) navigator.clipboard.writeText(t).then(function () { toast('اتنسخ — الصقه في واتساب'); }, function () { });
    }
  }

  /* ---------- تذكير في التقويم ---------- */
  function ics(grade, gov, e, subj) {
    if (!e.first) { toast('مفيش تاريخ أكيد نعمل عليه تذكير'); return; }
    var hm = e.sessions && e.sessions[0] ? parseHM(e.sessions[0].from) : null;
    var start = targetTs(e.first, hm || { H: 9, M: 0 });
    var end = start + 90 * 6e4;
    function z(t) { return new Date(t).toISOString().replace(/[-:]/g, '').replace(/\.\d+/, ''); }
    var title = 'امتحان ' + (subj || grade.label) + ' — ' + grade.label;
    var body = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//emtehanaty//app//AR', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', 'UID:' + grade.id + '-' + gov.id + '-' + e.first + '@emtehanaty.com',
      'DTSTAMP:' + z(Date.now()), 'DTSTART:' + z(start), 'DTEND:' + z(end),
      'SUMMARY:' + title, 'DESCRIPTION:مواعيد من امتحاناتي — ' + 'https://emtehanaty.com/dates/',
      'LOCATION:' + gov.name,
      'BEGIN:VALARM', 'TRIGGER:-P1D', 'ACTION:DISPLAY', 'DESCRIPTION:بكرة امتحانك — ' + (subj || grade.label), 'END:VALARM',
      'END:VEVENT', 'END:VCALENDAR'
    ].join('\r\n');
    var a = document.createElement('a');
    a.href = 'data:text/calendar;charset=utf-8,' + encodeURIComponent(body);
    a.download = 'emtehanaty-' + grade.id + '-' + gov.id + '.ics';
    a.click();
    toast('نزّل ملف التذكير — افتحه يتحفظ في تقويمك');
  }

  /* ---------- إشعار يوم قبل (أفضل جهد، من غير سيرفر) ---------- */
  function pushNext(grade, gov, e, subj) {
    if (!('serviceWorker' in navigator) || !navigator.serviceWorker.controller) return;
    if (!e.first) return;
    navigator.serviceWorker.controller.postMessage({
      type: 'next',
      payload: { first: e.first, subject: subj || '', grade: grade.label, gov: gov.name, url: '/app/?g=' + grade.id + '&v=' + gov.id }
    });
  }
  function askNotify() {
    if (!('Notification' in window) || Notification.permission !== 'default') return;
    if (!('serviceWorker' in navigator)) return;
    navigator.serviceWorker.ready.then(function (reg) {
      if (reg.periodicSync) {
        reg.periodicSync.register('exam-check', { minInterval: 12 * 3600 * 1000 }).catch(function () { });
      }
      Notification.requestPermission().catch(function () { });
    });
  }

  /* ---------- تشغيل ---------- */
  function init(data) {
    DATA = data;
    restore();
    buildPickers();
    render();
    if (state.g && state.v) askNotify();
  }

  document.addEventListener('DOMContentLoaded', function () {
    fetch('/app/data.json', { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(init)
      .catch(function () {
        var res = $('#result');
        res.hidden = false;
        res.innerHTML = '<div class="card card--empty"><p>البيانات مش راضية تحمّل. جرّب تحديث الصفحة، أو شوف <a href="/dates/">صفحة المواعيد</a>.</p></div>';
      });

    window.addEventListener('beforeinstallprompt', function (ev) {
      ev.preventDefault(); deferred = ev; render();
    });
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/app/sw.js', { scope: '/app/' }).catch(function () { });
    }
  });
})();
