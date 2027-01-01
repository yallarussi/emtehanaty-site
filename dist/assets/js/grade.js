/* امتحاناتي — اختر صفك مرة، والموقع يبقى بتاعك.
   التخزين في المتصفح بس (localStorage). مفيش حساب ومفيش كوكيز تتبع. */
(function (root) {
  'use strict';
  var KEY = 'emt.grade';
  var EmSearch = root.EmSearch;

  var GRADES = [
    { id: 'p1',  label: 'الأول الابتدائي',   short: 'أولى ابتدائي',  stage: 'ابتدائي' },
    { id: 'p2',  label: 'الثاني الابتدائي',  short: 'تانية ابتدائي', stage: 'ابتدائي' },
    { id: 'p3',  label: 'الثالث الابتدائي',  short: 'تالتة ابتدائي', stage: 'ابتدائي' },
    { id: 'p4',  label: 'الرابع الابتدائي',  short: 'رابعة ابتدائي', stage: 'ابتدائي' },
    { id: 'g5p', label: 'الخامس الابتدائي',  short: 'خامسة ابتدائي', stage: 'ابتدائي' },
    { id: 'g6p', label: 'السادس الابتدائي',  short: 'سادسة ابتدائي', stage: 'ابتدائي' },
    { id: 'g1p', label: 'الأول الإعدادي',    short: 'أولى إعدادي',   stage: 'إعدادي' },
    { id: 'g2p', label: 'الثاني الإعدادي',   short: 'تانية إعدادي',  stage: 'إعدادي' },
    { id: 'g3p', label: 'الثالث الإعدادي',   short: 'تالتة إعدادي',  stage: 'إعدادي' },
    { id: 'g1s', label: 'الأول الثانوي',     short: 'أولى ثانوي',    stage: 'ثانوي' },
    { id: 'g2s', label: 'الثاني الثانوي',    short: 'تانية ثانوي',   stage: 'ثانوي' },
    { id: 'g3s', label: 'الثالث الثانوي',    short: 'تالتة ثانوي',   stage: 'ثانوي' }
  ];

  function get() {
    try { return localStorage.getItem(KEY) || ''; } catch (e) { return ''; }
  }
  function set(id) {
    try { localStorage.setItem(KEY, id); } catch (e) {}
    document.dispatchEvent(new CustomEvent('grade:change', { detail: { grade: id } }));
  }
  function clear() {
    try { localStorage.removeItem(KEY); } catch (e) {}
    document.dispatchEvent(new CustomEvent('grade:change', { detail: { grade: '' } }));
  }
  function grade(id) {
    for (var i = 0; i < GRADES.length; i++) if (GRADES[i].id === id) return GRADES[i];
    return null;
  }

  // عدّاد مبني على التاريخ المحلي، من غير أي مكتبة.
  function daysUntil(iso) {
    var p = iso.split('-');
    var target = new Date(+p[0], +p[1] - 1, +p[2], 0, 0, 0, 0);
    var now = new Date();
    var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    return Math.round((target - today) / 86400000);
  }

  function nextSession(exams, id) {
    var g = exams.grades[id];
    if (!g || !g.sessions) return null;
    var best = null;
    for (var i = 0; i < g.sessions.length; i++) {
      var d = daysUntil(g.sessions[i].date);
      if (d < 0) continue;
      if (!best || d < daysUntil(best.date)) best = g.sessions[i];
    }
    return best;
  }

  /* ---------- أرقام عربية-هندية، ومفصولة عن الكلمة، وبمفرد/جمع صح ----------
     «23يوم» بتتقرا كلمة واحدة، و«16 مواد» غلط نحوي (١١ لفوق بياخد مفرد).
     الموقع بيستخدم ٢٣ في باقي صفحاته، فالاتنين مش يتخلطوا. */
  var AR_DIGITS = ['\u0660','\u0661','\u0662','\u0663','\u0664','\u0665','\u0666','\u0667','\u0668','\u0669'];
  function arNum(n) {
    return String(n).replace(/[0-9]/g, function (d) { return AR_DIGITS[+d]; });
  }
  function arParse(str) {
    var map = {'\u0660':'0','\u0661':'1','\u0662':'2','\u0663':'3','\u0664':'4','\u0665':'5','\u0666':'6','\u0667':'7','\u0668':'8','\u0669':'9'};
    var out = String(str).replace(/[\u0660-\u0669]/g, function (d) { return map[d]; }).replace(/[^0-9]/g, '');
    return out ? parseInt(out, 10) : 0;
  }
  function arCount(n, one, two, few, many) {
    var word;
    if (n === 1) word = one;
    else if (n === 2) word = two || few;
    else if (n >= 3 && n <= 10) word = few;
    else word = many || one;
    return '<bdi dir="ltr">' + arNum(n) + '</bdi> ' + word;
  }

  function countdownHTML(exams, id) {
    var g = exams.grades[id];
    if (!g) return '';
    var s = nextSession(exams, id);
    if (!s) {
      if (g.status === 'press' && g.window) {
        return '<p class="cd cd--press">المواعيد المتداولة: ' + g.window.split('/').join(' – ') +
               ' <span class="cd__tag">غير رسمي</span></p>';
      }
      return '<p class="cd cd--none">مفيش مواعيد منشورة لصفك لحد دلوقتي. ' +
             '<a href="/dates/">شوف صفحة المواعيد</a></p>';
    }
    var d = daysUntil(s.date);
    var when = d === 0 ? 'امتحانك النهاردة' : (d === 1 ? 'امتحانك بكرة' : 'يوم على امتحانك');
    // اللافتة لازم تقول مواعيد مين: العدّاد أوضح حاجة على الصفحة، والطالب بيصدّقه قبل أي نص تحته.
    var where = /القاهرة/.test(g.status_note)
      ? 'مواعيد <b>القاهرة والجيزة</b> — لو محافظتك تانية، <a href="/dates/">شوف صفحة المواعيد</a>'
      : 'مواعيد حسب بيان الوزارة — والجدول التفصيلي لكل مديرية. <a href="/dates/">شوف صفحة المواعيد</a>';
    return '<div class="cd"><span class="cd__num">' + arNum(d) + '</span> ' +
           '<span class="cd__unit">' + when + '</span>' +
           '<p class="cd__sub">' + s.subject + ' · <bdi dir="ltr">' + s.time + '</bdi></p>' +
           '<p class="cd__where">' + where + '</p>' +
           '<p class="cd__src">' + g.status_note + '</p></div>';
  }

  function subjectsFor(index, id) {
    var seen = {}, out = [];
    for (var i = 0; i < index.docs.length; i++) {
      var d = index.docs[i];
      if (d.g !== id) continue;
      if (seen[d.s]) { seen[d.s].n++; continue; }
      seen[d.s] = { s: d.s, n: 1 };
      out.push(seen[d.s]);
    }
    out.sort(function (a, b) { return b.n - a.n; });
    return out;
  }

  function homeHTML(index, exams, id) {
    var g = grade(id);
    if (!g) return '';
    var subs = subjectsFor(index, id);
    var total = index.docs.filter(function (d) { return d.g === id; }).length;
    var meta = total
      ? arCount(total, 'ملف', 'ملفان', 'ملفات', 'ملف') + ' · ' + arCount(subs.length, 'مادة', 'مادتان', 'مواد', 'مادة')
      : 'ملفات الصف ده لسه مش منزّلة — <a href="/g/' + id + '/">شوف صفحة الصف</a>';
    var h = '<section class="home">' +
      '<h2 class="home__title">' + g.label + '</h2>' +
      '<p class="home__meta">' + meta + '</p>' +
      countdownHTML(exams, id) +
      '<ul class="home__subs">';
    for (var i = 0; i < subs.length && i < 12; i++) {
      // العدّاد عربي-هندي زي باقي الموقع (قاعدة المكتب: اللي بيعدّ عربي-هندي)
      h += '<li><a href="#" data-q="' + subs[i].s + '">' + subs[i].s +
           ' <span class="pill"><bdi dir="ltr">' + arNum(subs[i].n) + '</bdi></span></a></li>';
    }
    h += '</ul></section>';
    return h;
  }

  var api = { GRADES: GRADES, get: get, set: set, clear: clear, grade: grade,
              daysUntil: daysUntil, nextSession: nextSession,
              countdownHTML: countdownHTML, homeHTML: homeHTML, subjectsFor: subjectsFor };
  /* ---------- صفحة الصف: اللي فيه ملفات الأول، والفاضي في سطر واحد ----------
     الحالة الفاضية كانت سبع كروت بتقول صفر، فالصفحة بتبان فاضية وهي مش فاضية. */
  function tidySubjects() {
    var list = document.querySelector('.subjects');
    if (!list) return;
    var items = [].slice.call(list.children).filter(function (li) { return li.querySelector('.subject'); });
    if (!items.length) return;
    var filled = [], empty = [];
    items.forEach(function (li) {
      var c = li.querySelector('.subject__count');
      var n = c ? arParse(c.textContent) : 0;
      (n > 0 ? filled : empty).push(li);
    });
    if (!empty.length) return;
    filled.forEach(function (li) { list.appendChild(li); });
    var box = document.createElement('li');
    box.className = 'subjects-empty';
    var det = document.createElement('details');
    var sum = document.createElement('summary');
    sum.innerHTML = empty.length === 1
      ? 'مادة واحدة لسه من غير ملفات'
      : arCount(empty.length, 'مادة', 'مادتان', 'مواد', 'مادة') + ' لسه من غير ملفات';
    var ul = document.createElement('ul');
    ul.className = 'subjects-empty__list';
    empty.forEach(function (li) { ul.appendChild(li); });
    det.appendChild(sum); det.appendChild(ul); box.appendChild(det);
    list.appendChild(box);
  }
  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tidySubjects);
    else tidySubjects();
  }

  /* ---------- العدّاد على صفحات الصف والورقة، من غير ما الزائر يختار حاجة ----------
     «٢٣ يوم على امتحانك» كان بيظهر بس لو الزائر اختار صفه قبل كده (localStorage)،
     يعني الزائر الجديد — وهو اللي بيهم — مكانش بيشوفه. الصف معروف من الـURL،
     فبنجيبه من هناك ونحط العدّاد في أول الصفحة. الرئيسية زي ما هي. */
  function gradeFromPath(path) {
    var m = path.match(/^\/(?:[a-z]{2}\/)?g\/([a-z0-9]+)\//);
    if (m) return m[1];
    m = path.match(/^\/(?:[a-z]{2}\/)?w\/emt-([a-z0-9]+)-/);
    if (m) {
      var g = m[1];
      if (g.indexOf('sng') === 0) g = 'g' + g.slice(3);   // sng3s → g3s
      return g;
    }
    return null;
  }

  function mountCountdown() {
    if (typeof document === 'undefined' || typeof fetch !== 'function') return;
    var id = gradeFromPath(location.pathname);
    if (!id) return;
    // الهيدر عنده .wrap بردو، فبناخد الـwrap اللي جواه العنوان — مش أول واحد في الصفحة.
    var h1 = document.querySelector('main h1') || document.querySelector('h1');
    var host = (h1 && h1.closest('.wrap')) || document.querySelector('main .wrap') || document.querySelector('main');
    if (!host || host.querySelector('.cd')) return;
    // طلب واحد للصفحة: لو الصفحة طلبت الملف قبل كده، بناخد نفس الـpromise.
    (window.__emExams || (window.__emExams = fetch('/assets/data/exams.json', { cache: 'no-cache' }).then(function (r) { return r.json(); })))
      .then(function (exams) {
        if (!exams || !exams.grades || !exams.grades[id]) return;
        var html = countdownHTML(exams, id);
        if (!html) return;
        var box = document.createElement('div');
        box.className = 'cd-mount';
        box.innerHTML = html;
        var head = host.querySelector('h1');
        var after = head ? (head.nextElementSibling || head) : null;
        if (after && after.parentNode === host) after.parentNode.insertBefore(box, after.nextSibling);
        else host.insertBefore(box, host.firstChild);
      })
      .catch(function () { /* الشبكة وقعت: الصفحة تفضل زي ما هي */ });
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountCountdown);
    else mountCountdown();
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.EmGrade = api;
})(this);
