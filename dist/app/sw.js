/* service worker — التطبيق بيشتغل أوفلاين، وبيحاول ينبّه قبل الامتحان بيوم */
var CACHE = 'emt-app-v1';
var SHELL = ['/app/', '/app/app.css', '/app/app.js', '/app/manifest.webmanifest',
             '/app/icon-192.png', '/app/icon-512.png', '/assets/style.css'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(SHELL.map(function (u) {
      return c.add(new Request(u, { cache: 'reload' })).catch(function () { });
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; })
      .map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

self.addEventListener('fetch', function (e) {
  var url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname === '/app/data.json') {
    // الشبكة الأول، والكاش لو مفيش نت — البيانات هي اللي بتتغيّر
    e.respondWith(fetch(e.request).then(function (r) {
      var copy = r.clone();
      caches.open(CACHE).then(function (c) { c.put('/app/data.json', copy); });
      return r;
    }).catch(function () { return caches.match('/app/data.json'); }));
    return;
  }
  if (url.pathname.indexOf('/app/') === 0 || url.pathname === '/assets/style.css') {
    e.respondWith(caches.match(e.request).then(function (hit) {
      return hit || fetch(e.request).then(function (r) {
        var copy = r.clone();
        caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
        return r;
      });
    }));
  }
});

self.addEventListener('message', function (e) {
  var d = e.data || {};
  if (d.type === 'next' && d.payload) {
    caches.open(CACHE).then(function (c) {
      c.put('/app/next.json', new Response(JSON.stringify(d.payload), {
        headers: { 'Content-Type': 'application/json' }
      }));
    });
  }
});

function cairoDate(ts) {
  var p = {};
  new Intl.DateTimeFormat('en-GB', { timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit' })
    .formatToParts(new Date(ts)).forEach(function (x) { p[x.type] = x.value; });
  return p.year + '-' + p.month + '-' + p.day;
}

self.addEventListener('periodicsync', function (e) {
  if (e.tag !== 'exam-check') return;
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return c.match('/app/next.json');
  }).then(function (r) {
    if (!r) return;
    return r.json().then(function (n) {
      if (!n.first) return;
      var today = cairoDate(Date.now());
      var tomorrow = cairoDate(Date.now() + 864e5);
      if (n.first !== tomorrow && n.first !== today) return;
      return self.registration.showNotification(
        n.first === today ? 'امتحانك النهاردة' : 'امتحانك بكرة',
        {
          body: (n.subject ? n.subject + ' — ' : '') + n.grade + '، ' + n.gov,
          icon: '/app/icon-192.png', badge: '/app/icon-192.png',
          data: { url: n.url || '/app/' }, tag: 'emt-exam'
        });
    });
  }));
});

self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  e.waitUntil(clients.openWindow((e.notification.data && e.notification.data.url) || '/app/'));
});
