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
console.log('IDIOMA_PRUEBA_OK');
