(function () {
'use strict';
var $ = function (s) { return document.querySelector(s); };
var view = $('#view');
var me = null, moment = null, posts = {}, scope = 'all';
var token = null, ready = false;
try { token = localStorage.getItem('li_token'); } catch (e) { token = null; }

function h(tag, attrs) {
  var el = document.createElement(tag);
  if (attrs) for (var k in attrs) {
    if (k === 'class') el.className = attrs[k];
    else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), attrs[k]);
    else if (attrs[k] !== false && attrs[k] != null) el.setAttribute(k, attrs[k]);
  }
  for (var i = 2; i < arguments.length; i++) {
    var c = arguments[i];
    if (c == null || c === false) continue;
    el.appendChild(typeof c === 'string' || typeof c === 'number' ? document.createTextNode(String(c)) : c);
  }
  return el;
}
function toast(msg) {
  var t = $('#toast'); t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(toast.t); toast.t = setTimeout(function () { t.classList.add('hidden'); }, 3200);
}
function api(method, path, body, raw) {
  var opt = { method: method, headers: {} };
  if (token) opt.headers.Authorization = 'Bearer ' + token;
  if (raw) { opt.body = raw; }
  else if (body) { opt.body = JSON.stringify(body); opt.headers['Content-Type'] = 'application/json'; }
  return fetch(path, opt).then(function (r) {
    return r.json().catch(function () { return {}; }).then(function (j) {
      if (r.status === 401 && token && path !== '/api/login') { logout(true); throw new Error('Bitte neu anmelden.'); }
      if (!r.ok) throw new Error(j.error || 'Fehler ' + r.status);
      return j;
    });
  });
}
function ago(t) {
  var s = Math.max(0, (Date.now() - t) / 1000);
  if (s < 60) return 'gerade eben';
  if (s < 3600) return 'vor ' + Math.floor(s / 60) + ' Min.';
  if (s < 86400) return 'vor ' + Math.floor(s / 3600) + ' Std.';
  return 'vor ' + Math.floor(s / 86400) + ' Tg.';
}
var ACC = { aqua: ['#2DE2E6', '#2DA8FF'], gold: ['#F2B84B', '#FF8A3D'], coral: ['#FF5A5F', '#FF9A6B'], violet: ['#A66BFF', '#5B8CFF'], lime: ['#9BE564', '#2DE2A6'], rose: ['#FF6BB5', '#FFB36B'] };
var BANNERS = [['insel', 'Insel'], ['nacht', 'Nacht'], ['vulkan', 'Vulkan'], ['wald', 'Wald'], ['eis', 'Eis'], ['sonne', 'Sonne']];
function setAc(el, a) { var c = ACC[a] || ACC.aqua; el.style.setProperty('--ac', c[0]); el.style.setProperty('--ac2', c[1]); return el; }
function avatar(uuid, name, style, ring) {
  var fig = style === 'figur';
  var d = h('div', { class: 'av' + (fig ? ' fig' : '') + (ring ? ' ring' : '') }, (name || '?').charAt(0).toUpperCase());
  var img = new Image(); img.alt = '';
  img.onload = function () { d.textContent = ''; d.appendChild(img); };
  img.src = 'https://mc-heads.net/' + (fig ? 'bust' : 'avatar') + '/' + encodeURIComponent(uuid) + '/128';
  return d;
}
function logout(silent) {
  if (token && !silent) api('POST', '/api/logout').catch(function () {});
  token = null; me = null;
  try { localStorage.removeItem('li_token'); } catch (e) {}
  location.hash = '#/login'; route();
}

// ------------------------------------------------------------ Moment
function loadMoment() {
  return api('GET', '/api/moment').then(function (m) {
    moment = m;
    var pill = $('#momentPill');
    pill.classList.toggle('hidden', !(m.active && !m.posted));
    return m;
  }).catch(function () {});
}
$('#momentPill').addEventListener('click', function () { location.hash = '#/new?moment=1'; });
setInterval(function () { if (token) loadMoment(); }, 30000);

// ------------------------------------------------------------ Beitrag
function openViewer(p) {
  var v = h('div', { class: 'viewer', onclick: function () { v.remove(); document.body.style.overflow = ''; } },
    h('button', { class: 'vx', 'aria-label': 'Schliessen' }, '\u2715'),
    h('img', { src: p.img, alt: 'Foto von ' + p.name }),
    h('div', { class: 'vcap' }, h('b', null, p.name), p.text ? ' ' + p.text : ''));
  document.body.style.overflow = 'hidden';
  document.body.appendChild(v);
}

function shareLink(p) {
  var url = location.origin + '/app#/p/' + p.id;
  if (navigator.share) { navigator.share({ title: 'Legenden Insel', text: p.name + ' auf der Legenden Insel', url: url }).catch(function () {}); return; }
  if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(function () { toast('Link kopiert.'); }, function () { toast(url); });
  else toast(url);
}

function postCard(p) {
  posts[p.id] = p;
  var card = setAc(h('article', { class: 'card' + (p.kind === 'moment' ? ' mo' : '') }), p.accent);
  var menu = null;
  var who = h('div', { class: 'who' },
    h('button', { class: 'nm', onclick: function () { location.hash = '#/u/' + encodeURIComponent(p.name); } },
      p.name, p.kind === 'moment' ? h('span', { class: 'tag' + (p.lateMin ? ' late' : '') }, p.lateMin ? 'MOMENT +' + p.lateMin + ' Min.' : 'MOMENT') : null),
    h('div', { class: 'sub' }, ago(p.time)));
  var more = h('button', { 'aria-label': 'Mehr', onclick: function () {
    if (menu) { menu.remove(); menu = null; return; }
    menu = h('div', { class: 'menu' }, p.mine
      ? h('button', { onclick: function () { if (confirm('Beitrag wirklich loeschen?')) api('DELETE', '/api/post/' + p.id).then(function () { card.remove(); toast('Geloescht.'); }).catch(function (e) { toast(e.message); }); } }, 'Loeschen')
      : h('button', { onclick: function () { api('POST', '/api/report/' + p.id).then(function () { toast('Danke, wir schauen es uns an.'); }).catch(function (e) { toast(e.message); }); menu.remove(); menu = null; } }, 'Melden'));
    card.style.position = 'relative'; card.appendChild(menu);
  } }, '\u22EF');
  card.appendChild(h('div', { class: 'ph' }, avatar(p.uuid, p.name, p.avatar, true), who, more));
  var img = h('img', { class: 'img', src: p.img, alt: 'Foto von ' + p.name, loading: 'lazy' });
  var lastTap = 0;
  var tapTimer = null;
  img.addEventListener('click', function () {
    var n = Date.now();
    if (n - lastTap < 320) { clearTimeout(tapTimer); burst.classList.remove('go'); void burst.offsetWidth; burst.classList.add('go'); if (!p.liked) like(); lastTap = 0; return; }
    lastTap = n;
    tapTimer = setTimeout(function () { openViewer(p); }, 320);
  });
  var burst = h('div', { class: 'burst' }, '\u2665');
  card.appendChild(h('div', { class: 'imgw' }, img, burst));
  var likeBtn = h('button', { 'aria-label': 'Gefaellt mir', onclick: like });
  function paintLike() {
    likeBtn.textContent = ''; likeBtn.className = p.liked ? 'liked' : '';
    likeBtn.appendChild(document.createTextNode(p.liked ? '\u2665' : '\u2661'));
    likeBtn.appendChild(h('span', null, String(p.likes)));
  }
  function like() {
    api('POST', '/api/like/' + p.id).then(function (r) { p.likes += r.liked ? 1 : -1; p.liked = r.liked; paintLike(); if (r.liked) { likeBtn.classList.add('pop'); } }).catch(function (e) { toast(e.message); });
  }
  paintLike();
  var cmBtn = h('button', { 'aria-label': 'Kommentare', onclick: function () { openComments(p, card); } });
  function paintCm() { cmBtn.textContent = '\uD83D\uDCAC'; cmBtn.appendChild(h('span', null, String(p.comments.length))); }
  paintCm();
  card.appendChild(h('div', { class: 'acts' }, likeBtn, cmBtn, h('button', { class: 'sp', 'aria-label': 'Teilen', onclick: function () { shareLink(p); } }, '\u2197')));
  if (p.text) {
    var tx = h('div', { class: 'txt' + (p.text.length > 110 ? ' clamp' : '') }, h('b', null, p.name), p.text);
    if (p.text.length > 110) tx.addEventListener('click', function () { tx.classList.toggle('clamp'); });
    card.appendChild(tx);
  }
  var cm = h('div', { class: 'cm' });
  function paintPreview() {
    cm.textContent = '';
    p.comments.slice(-2).forEach(function (c) { cm.appendChild(h('div', null, h('b', null, c.name + ' '), c.text)); });
    paintCm();
  }
  paintPreview();
  card.appendChild(cm);
  card._refresh = paintPreview;
  return card;
}

function openComments(p, card) {
  var sheet = $('#sheet'), body = $('#sheetBody'), input = $('#sheetInput');
  function paint() {
    body.textContent = '';
    if (!p.comments.length) body.appendChild(h('div', { class: 'center' }, 'Noch keine Kommentare.'));
    p.comments.forEach(function (c) {
      var row = h('div', { class: 'c' }, h('b', null, c.name), h('small', null, ago(c.time)));
      if (c.uuid === me.uuid || p.mine) row.appendChild(h('button', { onclick: function () {
        api('DELETE', '/api/comment/' + p.id + '/' + c.id).then(function () { p.comments = p.comments.filter(function (x) { return x.id !== c.id; }); paint(); if (card._refresh) card._refresh(); }).catch(function (e) { toast(e.message); });
      } }, 'Loeschen'));
      row.appendChild(h('div', null, c.text));
      body.appendChild(row);
    });
  }
  paint();
  $('#sheetTitle').textContent = 'Kommentare';
  sheet.classList.remove('hidden');
  $('#sheetForm').onsubmit = function (ev) {
    ev.preventDefault();
    var t = input.value.trim(); if (!t) return;
    api('POST', '/api/comment/' + p.id, { text: t }).then(function (c) {
      p.comments.push(c); input.value = ''; paint(); body.scrollTop = body.scrollHeight; if (card._refresh) card._refresh();
    }).catch(function (e) { toast(e.message); });
  };
}
$('#sheetClose').addEventListener('click', function () { $('#sheet').classList.add('hidden'); });
$('#sheet').addEventListener('click', function (e) { if (e.target === this) this.classList.add('hidden'); });

// ------------------------------------------------------------ Seiten
function page(vw) { window.ontouchstart = window.ontouchmove = window.ontouchend = null; view.textContent = ''; view.appendChild(vw); window.scrollTo(0, 0); }

function loginPage() {
  var err = h('div', { class: 'err' });
  var input = h('input', { maxlength: '9', placeholder: 'CODE', autocomplete: 'one-time-code', autocapitalize: 'characters', spellcheck: 'false' });
  var btn = h('button', { class: 'btn', type: 'submit' }, 'Anmelden');
  var form = h('form', { onsubmit: function (ev) {
    ev.preventDefault(); err.textContent = ''; btn.disabled = true;
    api('POST', '/api/login', { code: input.value }).then(function (r) {
      token = r.token; try { localStorage.setItem('li_token', token); } catch (e) {}
      ready = false; location.hash = '#/feed'; start();
    }).catch(function (e) { err.textContent = e.message; btn.disabled = false; });
  } }, input, err, btn);
  page(h('div', { class: 'login' },
    h('img', { src: '/icon-192.png', width: '84', height: '84', alt: '', style: 'border-radius:20px' }),
    h('h1', { class: 'big', style: 'margin-top:14px' }, 'Legenden Insel Feed'),
    h('div', { style: 'color:var(--mut)' }, 'Fotos und Momente von der Insel'),
    form,
    h('ol', { class: 'steps' },
      h('li', null, 'Geh auf den Minecraft-Server.'),
      h('li', null, 'Schreib im Chat ', h('code', null, '/feed'), '.'),
      h('li', null, 'Gib hier den Code ein (10 Minuten gueltig).'))));
}

function skeleton(n) {
  var w = h('div', { class: 'skw' });
  for (var i = 0; i < n; i++) w.appendChild(h('div', { class: 'card sk' }, h('div', { class: 'ph' }, h('div', { class: 'av shim' }), h('div', { class: 'who' }, h('div', { class: 'ln shim', style: 'width:40%' }), h('div', { class: 'ln shim', style: 'width:25%;margin-top:6px' }))), h('div', { class: 'img shim' })));
  return w;
}

function feedPage() {
  var list = h('div'), more = h('div', { class: 'sentinel' });
  var last = 0, loading = false, done = false, gen = 0;
  function tab(key, label) { return h('button', { class: scope === key ? 'on' : '', onclick: function () { scope = key; feedPage(); } }, label); }
  var stories = h('div', { class: 'stories' });
  var ptr = h('div', { class: 'ptr' }, '\u21BB');
  page(h('div', null, ptr, stories, h('div', { class: 'tabs' }, tab('all', 'Alle'), tab('following', 'Folge ich'), tab('discover', 'Entdecken')), list, more));
  loadStories(stories);
  function load(append) {
    if (loading || (append && done)) return;
    loading = true; var my = ++gen;
    if (!append) { list.textContent = ''; list.appendChild(skeleton(2)); last = 0; done = false; }
    var sc = scope === 'discover' ? 'all' : scope;
    api('GET', '/api/feed?scope=' + sc + (append && last ? '&before=' + last : '')).then(function (r) {
      if (my !== gen) return;
      if (!append) list.textContent = '';
      var grid = null;
      if (scope === 'discover') { grid = list.querySelector('.grid'); if (!grid) { grid = h('div', { class: 'grid disc' }); list.appendChild(grid); } }
      r.posts.forEach(function (p) {
        last = p.time;
        if (grid) { posts[p.id] = p; grid.appendChild(h('button', { onclick: function () { location.hash = '#/p/' + p.id; } }, h('img', { src: p.img, alt: '', loading: 'lazy' }), p.kind === 'moment' ? h('span', { class: 'tag tg' }, 'M') : null)); }
        else list.appendChild(postCard(p));
      });
      done = r.posts.length < 12;
      if (!append && !r.posts.length) list.appendChild(h('div', { class: 'center' }, h('div', { class: 'empty' }, '\uD83C\uDFDD\uFE0F'), h('p', { class: 'big' }, 'Noch nichts hier'),
        scope === 'following' ? 'Folge anderen Spielern, dann siehst du ihre Fotos hier.' : 'Sei der Erste und poste ein Foto!'));
    }).catch(function (e) { if (!append) list.textContent = ''; list.appendChild(h('div', { class: 'err center' }, e.message, h('p', null, h('button', { class: 'btn alt', onclick: function () { load(false); } }, 'Nochmal versuchen')))); })
      .then(function () { loading = false; });
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) { if (en[0].isIntersecting && last) load(true); }, { rootMargin: '600px' }).observe(more);
  }
  // Runterziehen zum Aktualisieren
  var y0 = null, pull = 0;
  function onStart(e) { y0 = window.scrollY <= 0 ? e.touches[0].clientY : null; pull = 0; }
  function onMove(e) { if (y0 == null) return; pull = Math.max(0, e.touches[0].clientY - y0); ptr.style.height = Math.min(70, pull / 2) + 'px'; ptr.classList.toggle('rdy', pull > 130); }
  function onEnd() { if (y0 != null && pull > 130) { loadStories((stories.textContent = '', stories)); load(false); } ptr.style.height = ''; ptr.classList.remove('rdy'); y0 = null; }
  window.ontouchstart = onStart; window.ontouchmove = onMove; window.ontouchend = onEnd;
  load(false);
}

function loadStories(box) {
  function go() { location.hash = '#/moment'; }
  var mine = h('button', { class: 'st', onclick: function () { if (moment && moment.active && !moment.posted) location.hash = '#/new?moment=1'; else go(); } },
    h('div', { class: 'rg' + (moment && moment.active && !moment.posted ? ' add' : ' off') }, moment && moment.active && !moment.posted ? '+' : avatar(me.uuid, me.name, me.avatar)),
    h('span', null, moment && moment.active && !moment.posted ? 'Dein Moment' : 'Du'));
  box.appendChild(mine);
  api('GET', '/api/feed?scope=moments').then(function (r) {
    var seen = {};
    r.posts.forEach(function (p) {
      if (seen[p.uuid]) return; seen[p.uuid] = 1;
      box.appendChild(h('button', { class: 'st', onclick: go }, setAc(h('div', { class: 'rg' }, avatar(p.uuid, p.name, p.avatar)), p.accent), h('span', null, p.name)));
    });
  }).catch(function () {
    box.appendChild(h('button', { class: 'st', onclick: go }, h('div', { class: 'rg off' }, '\uD83D\uDD12'), h('span', null, 'Momente')));
  });
}

function momentPage() {
  var box = h('div');
  page(box);
  loadMoment().then(function (m) {
    box.textContent = '';
    if (!m) return;
    if (m.active && !m.posted) {
      box.appendChild(h('div', { class: 'center' }, h('p', { class: 'big' }, 'Es ist Moment-Zeit!'),
        h('p', null, 'Mach jetzt ein Foto von dem, was du gerade machst.'),
        h('p', null, h('a', { class: 'btn', href: '#/new?moment=1' }, 'Moment posten'))));
      return;
    }
    if (!m.posted) {
      box.appendChild(h('div', { class: 'center' }, h('p', { class: 'big' }, m.started ? 'Du hast den Moment verpasst' : 'Heute noch kein Moment'),
        m.started ? 'Du kannst ihn noch spaet posten - dann steht dabei, wie spaet du warst.' : 'Irgendwann heute kommt eine Ansage im Spiel. Dann hast du ein paar Minuten Zeit.',
        m.started ? h('p', null, h('a', { class: 'btn', href: '#/new?moment=1' }, 'Spaet posten')) : null));
      return;
    }
    var list = h('div');
    box.appendChild(h('div', { class: 'center', style: 'padding-bottom:6px' }, h('p', { class: 'big' }, 'Momente von heute')));
    box.appendChild(list);
    api('GET', '/api/feed?scope=moments').then(function (r) {
      r.posts.forEach(function (p) { list.appendChild(postCard(p)); });
      if (!r.posts.length) list.appendChild(h('div', { class: 'center' }, 'Noch keine Momente.'));
    }).catch(function (e) { list.appendChild(h('div', { class: 'err center' }, e.message)); });
  });
}

function newPage(params) {
  var blob = null, kind = params.get('moment') ? 'moment' : 'post';
  var canvas = h('canvas', { width: '10', height: '10', class: 'hidden' });
  var hintEl = h('span', null, '\uD83D\uDCF7 Foto aufnehmen oder auswaehlen');
  var file = h('input', { type: 'file', accept: 'image/*', capture: 'environment', onchange: function () {
    var f = file.files[0]; if (!f) return;
    var url = URL.createObjectURL(f), im = new Image();
    im.onload = function () {
      var max = 1280, s = Math.min(1, max / Math.max(im.width, im.height));
      canvas.width = Math.round(im.width * s); canvas.height = Math.round(im.height * s);
      canvas.getContext('2d').drawImage(im, 0, 0, canvas.width, canvas.height);
      canvas.classList.remove('hidden'); hintEl.classList.add('hidden');
      canvas.toBlob(function (b) { blob = b; URL.revokeObjectURL(url); }, 'image/jpeg', 0.85);
    };
    im.onerror = function () { toast('Dieses Bild kann nicht gelesen werden.'); };
    im.src = url;
  } });
  var text = h('textarea', { rows: '2', maxlength: '200', placeholder: 'Schreib etwas dazu ...' });
  var send = h('button', { class: 'btn', style: 'width:100%', onclick: function () {
    if (!blob) { toast('Waehl zuerst ein Foto.'); return; }
    send.disabled = true; send.textContent = 'Wird hochgeladen ...';
    api('POST', '/api/post?kind=' + kind + '&text=' + encodeURIComponent(text.value), null, blob).then(function () {
      toast(kind === 'moment' ? 'Moment gepostet!' : 'Gepostet!'); loadMoment(); location.hash = kind === 'moment' ? '#/moment' : '#/feed';
    }).catch(function (e) { toast(e.message); send.disabled = false; send.textContent = 'Posten'; });
  } }, 'Posten');
  var bPost = h('button', { class: kind === 'post' ? 'on' : '', onclick: function () { kind = 'post'; paintKind(); } }, 'Beitrag');
  var bMom = h('button', { onclick: function () { kind = 'moment'; paintKind(); } }, 'Moment');
  function paintKind() { bPost.className = kind === 'post' ? 'on' : ''; bMom.className = kind === 'moment' ? 'on' : ''; }
  page(h('div', { class: 'compose' }, h('label', { class: 'pick' }, file, canvas, hintEl),
    h('div', { class: 'opt' }, bPost, bMom), text, send));
  loadMoment().then(function (m) {
    if (!m || !m.started || m.posted) { bMom.disabled = true; if (kind === 'moment') { kind = 'post'; } }
    paintKind();
  });
}

function profilePage(key) {
  var box = h('div');
  page(box);
  var tabKind = 'post';
  api('GET', '/api/user/' + encodeURIComponent(key)).then(function (u) {
    if (u.isMe) me = Object.assign(me || {}, u);
    var follow = null;
    if (!u.isMe) {
      follow = h('button', { class: 'btn' + (u.iFollow ? ' alt' : ''), onclick: function () {
        api('POST', '/api/follow/' + u.uuid).then(function (r) { profilePage(key); }).catch(function (e) { toast(e.message); });
      } }, u.iFollow ? 'Du folgst' : 'Folgen');
    }
    var head = setAc(h('div', { class: 'pbox' }, h('div', { class: 'bn ' + u.banner }),
      h('div', { class: 'pin' }, avatar(u.uuid, u.name, u.avatar, true), h('div', { class: 'nm' }, u.name),
        u.bio ? h('div', { class: 'bio' }, u.bio) : null,
        h('div', { class: 'stats' }, h('div', null, h('b', null, u.posts.length), 'Beitraege'), h('div', null, h('b', null, u.followers), 'Follower'), h('div', null, h('b', null, u.following), 'Folgt')),
        h('div', { class: 'row' }, follow, u.isMe ? h('button', { class: 'btn', onclick: function () { location.hash = '#/edit'; } }, 'Profil anpassen') : null))), u.accent);
    box.appendChild(head);
    var tabs = h('div', { class: 'tabs' });
    var grid = h('div', { class: 'grid' });
    function paint() {
      tabs.textContent = ''; grid.textContent = '';
      [['post', 'Beitraege'], ['moment', 'Momente']].forEach(function (t) {
        tabs.appendChild(h('button', { class: tabKind === t[0] ? 'on' : '', onclick: function () { tabKind = t[0]; paint(); } }, t[1]));
      });
      var list = u.posts.filter(function (p) { return p.kind === tabKind; });
      list.sort(function (a, b) { return (b.id === u.pinned) - (a.id === u.pinned) || b.time - a.time; });
      list.forEach(function (p) {
        posts[p.id] = p;
        grid.appendChild(h('button', { onclick: function () { location.hash = '#/p/' + p.id; } },
          h('img', { src: p.img, alt: '', loading: 'lazy' }),
          p.kind === 'moment' ? h('span', { class: 'tag tg' }, 'M') : null,
          p.id === u.pinned ? h('span', { class: 'pn' }, '\uD83D\uDCCC') : null));
      });
      if (!list.length) grid.appendChild(h('div', { class: 'center', style: 'grid-column:1/-1' }, u.isMe ? 'Poste dein erstes Foto mit dem + unten.' : 'Noch nichts hier.'));
    }
    paint();
    box.appendChild(setAc(tabs, u.accent)); box.appendChild(grid);
    if (u.isMe) {
      box.appendChild(h('div', { class: 'hint' }, 'Tipp: Oeffne das Browser-Menue und waehle "Zum Startbildschirm", dann hast du die App wie jede andere auf dem Handy.'));
      box.appendChild(h('p', { style: 'text-align:center' }, h('button', { class: 'btn alt', onclick: function () { logout(false); } }, 'Abmelden')));
    }
  }).catch(function (e) { box.appendChild(h('div', { class: 'err center' }, e.message)); });
}

function editPage() {
  var box = h('div', { class: 'ed' });
  page(box);
  api('GET', '/api/user/' + encodeURIComponent(me.uuid)).then(function (u) {
    var st = { bio: u.bio, accent: u.accent, banner: u.banner, avatar: u.avatar, pinned: u.pinned };
    var prev = h('div'), bio, cnt = h('div', { class: 'cnt' });
    function paintPrev() {
      prev.textContent = '';
      prev.appendChild(setAc(h('div', { class: 'pbox' }, h('div', { class: 'bn mini ' + st.banner }),
        h('div', { class: 'pin', style: 'margin-top:-34px' }, avatar(u.uuid, u.name, st.avatar, true), h('div', { class: 'nm' }, u.name), st.bio ? h('div', { class: 'bio' }, st.bio) : null)), st.accent));
      setAc(box, st.accent);
    }
    bio = h('textarea', { rows: '3', maxlength: '120', placeholder: 'Erzaehl etwas ueber dich ...', oninput: function () { st.bio = bio.value; cnt.textContent = bio.value.length + ' / 120'; paintPrev(); } });
    bio.value = st.bio; cnt.textContent = st.bio.length + ' / 120';
    var sw = h('div', { class: 'sw' }), bns = h('div', { class: 'bns' }), seg = h('div', { class: 'seg' }), pins = h('div', { class: 'pins' });
    function paintOpts() {
      sw.textContent = ''; bns.textContent = ''; seg.textContent = ''; pins.textContent = '';
      Object.keys(ACC).forEach(function (k) {
        sw.appendChild(h('button', { class: st.accent === k ? 'on' : '', 'aria-label': k, style: 'background:linear-gradient(135deg,' + ACC[k][0] + ',' + ACC[k][1] + ')', onclick: function () { st.accent = k; paintOpts(); paintPrev(); } }));
      });
      BANNERS.forEach(function (b) {
        bns.appendChild(h('button', { class: st.banner === b[0] ? 'on' : '', onclick: function () { st.banner = b[0]; paintOpts(); paintPrev(); } }, h('div', { class: 'bn mini ' + b[0] }), h('span', null, b[1])));
      });
      [['kopf', 'Kopf'], ['figur', 'Figur']].forEach(function (a) {
        seg.appendChild(h('button', { class: st.avatar === a[0] ? 'on' : '', onclick: function () { st.avatar = a[0]; paintOpts(); paintPrev(); } }, a[1]));
      });
      u.posts.forEach(function (p) {
        pins.appendChild(h('button', { class: st.pinned === p.id ? 'on' : '', onclick: function () { st.pinned = st.pinned === p.id ? '' : p.id; paintOpts(); } }, h('img', { src: p.img, alt: '' })));
      });
      if (!u.posts.length) pins.appendChild(h('div', { style: 'grid-column:1/-1;color:var(--mut);font-size:14px' }, 'Du hast noch keine Beitraege zum Anpinnen.'));
    }
    paintOpts(); paintPrev();
    var save = h('button', { class: 'btn', onclick: function () {
      save.disabled = true;
      api('POST', '/api/profile', st).then(function (r) { me = Object.assign(me, r); toast('Profil gespeichert!'); location.hash = '#/me'; }).catch(function (e) { toast(e.message); save.disabled = false; });
    } }, 'Speichern');
    box.appendChild(h('div', { class: 'big' }, 'Profil anpassen'));
    box.appendChild(prev);
    box.appendChild(h('div', null, h('h3', null, 'Ueber mich'), bio, cnt));
    box.appendChild(h('div', null, h('h3', null, 'Farbe'), sw));
    box.appendChild(h('div', null, h('h3', null, 'Banner'), bns));
    box.appendChild(h('div', null, h('h3', null, 'Dein Bild'), seg));
    box.appendChild(h('div', null, h('h3', null, 'Angepinnter Beitrag'), pins));
    box.appendChild(h('div', { class: 'savebar' }, h('button', { class: 'btn alt', onclick: function () { location.hash = '#/me'; } }, 'Abbrechen'), save));
  }).catch(function (e) { box.appendChild(h('div', { class: 'err center' }, e.message)); });
}

function postPage(id) {
  var p = posts[id];
  if (!p) { location.hash = '#/feed'; return; }
  page(h('div', null, h('p', null, h('button', { class: 'btn alt', onclick: function () { history.back(); } }, '\u2190 Zurueck')), postCard(p)));
}

// ------------------------------------------------------------ Routing
function route() {
  var raw = (location.hash || '#/feed').slice(1);
  var q = raw.indexOf('?'), path = q < 0 ? raw : raw.slice(0, q), params = new URLSearchParams(q < 0 ? '' : raw.slice(q + 1));
  var on = path === '/login';
  $('#bar').classList.toggle('hidden', on);
  document.querySelectorAll('#bar button').forEach(function (b) {
    var g = b.getAttribute('data-go').slice(1);
    b.classList.toggle('on', path === g || (g === '/me' && path === '/edit') || (g === '/me' && path.indexOf('/u/') === 0 && me && decodeURIComponent(path.slice(3)) === me.name));
  });
  if (!token && !on) { location.hash = '#/login'; return; }
  if (token && !ready && !on) return;
  if (on) return loginPage();
  if (path === '/feed') return feedPage();
  if (path === '/moment') return momentPage();
  if (path === '/new') return newPage(params);
  if (path === '/edit') return me ? editPage() : null;
  if (path === '/me') return me ? profilePage(me.uuid) : null;
  if (path.indexOf('/u/') === 0) return profilePage(decodeURIComponent(path.slice(3)));
  if (path.indexOf('/p/') === 0) return postPage(path.slice(3));
  location.hash = '#/feed';
}
$('#bar').addEventListener('click', function (e) {
  var b = e.target.closest('button'); if (b) location.hash = b.getAttribute('data-go');
});
window.addEventListener('hashchange', route);

function start() {
  if (!token) { ready = true; route(); return; }
  api('GET', '/api/me').then(function (m) { me = m; return loadMoment(); }).then(function () { ready = true; route(); }).catch(function () { ready = true; if (me) route(); });
}
start();
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
  window.addEventListener('load', function () { navigator.serviceWorker.register('/sw.js').catch(function () {}); });
}
})();
