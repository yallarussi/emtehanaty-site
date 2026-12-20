/* امتحاناتي — بحث واحد على كل الملفات
   كل الحاجة client-side: مفيش سيرفر، مفيش حساب، مفيش تتبع. */
(function (root) {
  'use strict';

  var AR_DIGITS = { '٠':'0','١':'1','٢':'2','٣':'3','٤':'4','٥':'5','٦':'6','٧':'7','٨':'8','٩':'9' };

  // تطبيع عربي: الهمزات والألف والتاء المربوطة والياء، والتشكيل، والتطويل، والأرقام الهندية.
  function norm(s) {
    if (!s) return '';
    return String(s)
      .replace(/[\u0660-\u0669]/g, function (d) { return AR_DIGITS[d]; })
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')   // تشكيل + تطويل
      .replace(/[\u0623\u0625\u0622\u0671]/g, '\u0627') // أ إ آ ٱ -> ا
      .replace(/\u0649/g, '\u064A')                   // ى -> ي
      .replace(/\u0629/g, '\u0647')                   // ة -> ه
      .replace(/\u0624/g, '\u0648')                   // ؤ -> و
      .replace(/\u0626/g, '\u064A')                   // ئ -> ي
      .replace(/[^\w\u0600-\u06FF ]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .toLowerCase();
  }

  // «ال» في الأول بتتشال عشان «الاحياء» و«احياء» يلاقوا بعض.
  function stripAl(t) { return t.replace(/(^|\s)ال(?=[\u0600-\u06FF]{2})/g, '$1'); }

  function tokens(q) {
    var n = norm(q);
    if (!n) return [];
    return stripAl(n).split(' ').filter(function (t) { return t.length > 0; });
  }

  var LABEL = {
    exam_paper: 'ورقة امتحان', answer_model: 'نموذج إجابة', indicative_model: 'نموذج استرشادي',
    exam_specification: 'مواصفات', textbook: 'كتاب الوزارة', weekly_assessment: 'تقييم أسبوعي',
    assessment_book: 'كتاب تقييم', special_needs_bundle: 'ذوي احتياجات'
  };

  function Index(docs) {
    this.docs = docs;
    this.hay = new Array(docs.length);
    for (var i = 0; i < docs.length; i++) {
      var d = docs[i];
      this.hay[i] = stripAl(norm(d.t + ' ' + d.s + ' ' + d.y + ' ' + d.k + ' ' + (LABEL[d.k] || '') + ' ' + (d.a || '')));
    }
  }

  Index.prototype.search = function (q, opts) {
    opts = opts || {};
    var toks = tokens(q);
    if (!toks.length) return [];
    var out = [], hay = this.hay, docs = this.docs;
    for (var i = 0; i < docs.length; i++) {
      if (opts.grade && docs[i].g !== opts.grade) continue;
      var h = hay[i], score = 0, ok = true;
      for (var j = 0; j < toks.length; j++) {
        var at = h.indexOf(toks[j]);
        if (at === -1) { ok = false; break; }
        score += (at === 0 || h.charAt(at - 1) === ' ') ? 3 : 1;   // بداية كلمة أقوى
        if (at < 40) score += 1;                                    // أول العنوان
      }
      if (!ok) continue;
      out.push({ d: docs[i], s: score });
    }
    out.sort(function (a, b) { return b.s - a.s || a.d.t.length - b.d.t.length; });
    return out.slice(0, opts.limit || 30).map(function (x) { return x.d; });
  };

  // بحث فوري بحرف واحد برضه بيشتغل، بس من أول حرفين.
  Index.prototype.live = function (q, opts) {
    var t = tokens(q);
    if (!t.length) return [];
    if (t.join('').length < 2) return [];
    return this.search(q, opts);
  };


  // كل النصوص اللي بتظهر للطالب في مكان واحد. الصفحة بتستدعيها، مش بتكتبها.
  var STR = {
    empty: 'مفيش حاجة بالاسم ده. جرّب كلمة أقل أو اسم المادة لوحدها.',
    emptyFiltered: 'مفيش حاجة في صفك بالاسم ده. البحث دلوقتي محدود على صفك اللي اخترته.',
    dropGrade: 'شيل فلتر الصف',
    hint: 'اكتب حاجة من العنوان أو المادة أو السنة أو نوع الملف.',
    results: function (n) { return n + ' نتيجة'; }
  };

  var api = { norm: norm, tokens: tokens, Index: Index, LABEL: LABEL, STR: STR };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.EmSearch = api;
})(this);
