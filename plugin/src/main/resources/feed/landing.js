(function () {
'use strict';
var $ = function (s) { return document.querySelector(s); };
var token = null;
try { token = localStorage.getItem('li_token'); } catch (e) {}
var standalone = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone;
if (standalone) { location.replace('/app'); return; }
if (token) { $('#open').classList.remove('hidden'); }

$('#codeForm').addEventListener('submit', function (ev) {
  ev.preventDefault();
  var err = $('#err'); err.textContent = '';
  var code = $('#code').value.trim();
  if (!code) { err.textContent = 'Gib deinen Code ein.'; return; }
  fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code: code }) })
    .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (!r.ok) throw new Error(j.error || 'Fehler ' + r.status); return j; }); })
    .then(function (j) { try { localStorage.setItem('li_token', j.token); } catch (e) {} location.href = '/app'; })
    .catch(function (e) { err.textContent = e.message; });
});

var how = $('#how'), ua = navigator.userAgent || '';
var ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
var android = /Android/.test(ua);
function tip(text, me) { var li = document.createElement('li'); li.textContent = text; if (me) li.className = 'me'; how.appendChild(li); }
tip('iPhone / iPad (Safari): Tippe auf Teilen und dann auf "Zum Home-Bildschirm".', ios);
tip('Android (Chrome): Tippe auf "App installieren" oder im Men\u00fc auf "App installieren" bzw. "Zum Startbildschirm".', android);
tip('PC (Chrome oder Edge): Klicke rechts in der Adressleiste auf das Installieren-Symbol.', !ios && !android);
if (location.protocol !== 'https:' && location.hostname !== 'localhost') {
  tip('Hinweis: Die Installation als App klappt nur \u00fcber eine https-Adresse.', false);
}
var deferred = null;
window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); deferred = e; $('#installBtn').classList.remove('hidden'); });
$('#installBtn').addEventListener('click', function () {
  if (!deferred) return;
  deferred.prompt();
  deferred.userChoice.finally(function () { deferred = null; $('#installBtn').classList.add('hidden'); });
});
window.addEventListener('appinstalled', function () { $('#installInfo').textContent = 'Installiert! Du findest die App jetzt auf deinem Startbildschirm.'; });
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
  navigator.serviceWorker.register('/sw.js').catch(function () {});
}
})();
