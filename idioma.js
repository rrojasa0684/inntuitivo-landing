/* Idioma del sitio (2-dic-2026): T() para los textos de JavaScript, detección de la primera visita y memoria de la elección. */
// Robots que nunca van a /en/ (incluye Google-InspectionTool de Search Console; «google-» a secas no se agrega: atraparía herramientas ajenas a robots).
function esRobot(ua) { return /bot|crawl|spider|slurp|lighthouse|headless|preview|inspectiontool/i.test(String(ua || '')); }
function elegirIdioma(e) {
  if (e.guardado === 'es' || e.guardado === 'en') return e.guardado;
  if (e.robot || e.mismoSitio) return 'es';
  var l = String((e.lenguajes && e.lenguajes[0]) || '').toLowerCase();
  if (!l) return 'es';
  if (l.indexOf('en') === 0) return 'en';
  if (l.indexOf('es') === 0) return 'es';
  var z = String(e.zona || '');
  if (/^America\/(Argentina\/|Bogota|Caracas|Costa_Rica|El_Salvador|Guatemala|Guayaquil|La_Paz|Lima|Managua|Mexico_City|Monterrey|Merida|Montevideo|Panama|Asuncion|Santiago|Santo_Domingo|Tegucigalpa|Sao_Paulo|Havana|Cancun|Tijuana|Hermosillo|Chihuahua|Mazatlan|Puerto_Rico)/.test(z) || z === 'Europe/Madrid' || z === 'Atlantic/Canary') return 'es';
  return 'en';
}
if (typeof window !== 'undefined') {
  window.T = function (s) { var d = window.I18N; return d && Object.prototype.hasOwnProperty.call(d, s) ? d[s] : s; };
  // TF('Hola {nombre}', {nombre: x}): frase completa con huecos, para que el inglés pueda cambiar el orden de las palabras.
  window.TF = function (s, v) { s = window.T(s); for (var k in v) { s = s.split('{' + k + '}').join(v[k]); } return s; };
  (function () {
    var ls = null, ruta = location.pathname;
    try { ls = window.localStorage; } catch (x) { ls = null; }
    // Los formularios que envían a la API (prueba gratis, demo) llevan el idioma de la página: la API contesta y guarda la cuenta en ese idioma.
    document.addEventListener('submit', function (ev) {
      var f = ev.target;
      if (document.documentElement.lang !== 'en' || !f || !f.action || f.action.indexOf('https://api.inntuitivo.com') !== 0 || f.querySelector('input[name="idioma"]')) return;
      var h = document.createElement('input'); h.type = 'hidden'; h.name = 'idioma'; h.value = 'en'; f.appendChild(h);
    }, true);
    document.addEventListener('click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a[data-idioma]');
      if (a && ls) { try { ls.setItem('idioma', a.getAttribute('data-idioma')); } catch (x) { /* sin memoria: la elección vale solo esta vez */ } }
    });
    if (ruta === '/' || ruta === '/index.html') {
      var host = '';
      try { host = document.referrer ? new URL(document.referrer).host : ''; } catch (x) { host = ''; }
      var d = elegirIdioma({
        guardado: ls && ls.getItem('idioma'), robot: navigator.webdriver || esRobot(navigator.userAgent),
        mismoSitio: host === location.host, lenguajes: navigator.languages || [navigator.language],
        zona: (Intl.DateTimeFormat().resolvedOptions() || {}).timeZone
      });
      if (d === 'en') { window.__irAEn = true; location.replace('/en/' + location.search + location.hash); }      // 4-dic: la visita se cuenta en /en/, no también aquí (Umami contaba el inglés dos veces)
    }
    if (document.documentElement.hasAttribute('data-404') && ruta.indexOf('/en/') === 0 && ruta !== '/en/404.html') location.replace('/en/404.html');
    // 11-dic-2026: el texto legal de la prueba que envía (términos §7 y privacidad) se publica SOLO cuando Ricardo aprueba la decisión en el panel: el motor responde 404 antes y la página queda con el texto vigente.
    if (/(^|\/)(terminos|privacidad)(\.html)?$/.test(ruta) && window.fetch) {
      var en = document.documentElement.lang === 'en';
      fetch('https://api.inntuitivo.com/legal/prueba-envia', { credentials: 'omit' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (t) {
        if (!t) return;
        var ps = document.getElementsByTagName('p'), vieja = en ? 'No emails are sent during the trial.' : 'Durante la prueba no se envía ningún correo.', i, p;
        for (i = 0; i < ps.length; i++) {
          p = ps[i];
          if (t[en ? 'terminos_en' : 'terminos_es'] && p.textContent.indexOf(vieja) >= 0 && p.children.length === 0) p.textContent = p.textContent.replace(vieja, t[en ? 'terminos_en' : 'terminos_es']);
          else if (t[en ? 'privacidad_en' : 'privacidad_es'] && p.firstElementChild && p.firstElementChild.textContent === (en ? 'Free trial:' : 'Prueba gratis:') && !p.getAttribute('data-legal')) {
            p.setAttribute('data-legal', '1'); p.appendChild(document.createTextNode(' ' + t[en ? 'privacidad_en' : 'privacidad_es']));
          }
        }
      }).catch(function () { /* sin respuesta: queda el texto vigente */ });
    }
  })();
}
if (typeof module !== 'undefined') module.exports = { elegirIdioma: elegirIdioma };
