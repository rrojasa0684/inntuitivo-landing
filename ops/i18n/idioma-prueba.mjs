// Prueba de la detección de idioma de la primera visita (2-dic-2026). Función pura: sin navegador.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const elegirIdioma = new Function(readFileSync(new URL('../../idioma.js', import.meta.url), 'utf8') + '; return elegirIdioma;')();

const base = { guardado: null, robot: false, mismoSitio: false, lenguajes: ['es-CR'], zona: 'America/Costa_Rica' };
const caso = (nombre, cambio, esperado) => assert.equal(elegirIdioma({ ...base, ...cambio }), esperado, nombre);

caso('navegador en español', {}, 'es');
caso('navegador en inglés', { lenguajes: ['en-US'], zona: 'America/New_York' }, 'en');
caso('inglés aunque la zona sea de Latinoamérica', { lenguajes: ['en-US'] }, 'en');
caso('la elección guardada manda sobre el idioma', { guardado: 'es', lenguajes: ['en-US'] }, 'es');
caso('la elección guardada en inglés manda', { guardado: 'en', lenguajes: ['es-MX'] }, 'en');
caso('un robot nunca va a /en/', { robot: true, lenguajes: ['en-US'] }, 'es');
caso('quien viene de otra página del sitio no rebota', { mismoSitio: true, lenguajes: ['en-US'] }, 'es');
caso('otro idioma con zona fuera de Latinoamérica: inglés', { lenguajes: ['de-DE'], zona: 'Europe/Berlin' }, 'en');
caso('otro idioma con zona de Latinoamérica: español', { lenguajes: ['pt-BR'], zona: 'America/Sao_Paulo' }, 'es');
caso('sin datos: español', { lenguajes: [], zona: '' }, 'es');
const esRobot = new Function(readFileSync(new URL('../../idioma.js', import.meta.url), 'utf8') + '; return esRobot;')();
for (const ua of ['Mozilla/5.0 (compatible; Google-InspectionTool/1.0)', 'Googlebot/2.1', 'Mozilla/5.0 HeadlessChrome/120 Safari/537.36', 'Lighthouse'])
  assert.equal(esRobot(ua), true, 'robot: ' + ua);
for (const ua of ['Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36 Edg/120', '', undefined])
  assert.equal(esRobot(ua), false, 'persona: ' + ua);
// Umami contaba las visitas en inglés dos veces (la portada en español y luego /en/): la portada no manda la vista sola y quien se redirige a /en/ no la manda.
const portada = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
assert.match(portada, /analytics\.inntuitivo\.com\/script\.js"[^>]*data-auto-track="false"/s, 'la portada manda la vista de página ella misma');
assert.match(portada, /if \(!window\.__irAEn\) track\(\);/, 'la portada no cuenta si se redirige a /en/');
assert.match(readFileSync(new URL('../../idioma.js', import.meta.url), 'utf8'), /window\.__irAEn = true; location\.replace\('\/en\/'/, 'idioma.js marca la redirección antes de salir');
console.log('IDIOMA_PRUEBA_OK');
