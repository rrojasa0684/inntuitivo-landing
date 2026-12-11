// 11-dic-2026 (parte 7): escribe en el HTML ESTÁTICO de términos y privacidad (es y en) el texto legal de la prueba que envía, tal como lo sirve el motor SOLO tras la decisión «publicar».
// Uso: node legal-prueba-aplicar.mjs nuevo.json [carpeta]   -> imprime «cambiado=1» si modificó algún archivo, «cambiado=0» si ya coincidía. Sin JavaScript en la página: el texto queda en el HTML.
// Idempotente: el texto va dentro de <span data-legal="prueba">…</span>; una corrida repetida lo deja igual y un texto nuevo reemplaza el interior. Si la estructura de la página cambió (no hay frase vieja ni span), no toca nada y falla.
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

export const CLAVES = ['terminos_es', 'terminos_en', 'privacidad_es', 'privacidad_en'];
// Solo las páginas en español: las de en/ las GENERA ops/i18n/i18n.py build desde el catálogo (nunca se editan a mano); legal-prueba-catalogo.py agrega los pares con el texto en inglés.
const ARCHIVOS = { terminos_es: 'terminos.html', privacidad_es: 'privacidad.html' };
const VIEJA = { terminos_es: 'Durante la prueba no se envía ningún correo.', terminos_en: 'No emails are sent during the trial.' };
const ROTULO = { privacidad_es: '<strong>Prueba gratis:</strong>', privacidad_en: '<strong>Free trial:</strong>' };
const SPAN = /<span data-legal="prueba">[\s\S]*?<\/span>/;

export function validar(d) {
  if (!d || typeof d !== 'object') throw new Error('JSON inválido');
  for (const k of CLAVES) {
    const t = d[k];
    if (typeof t !== 'string' || t.length < 40 || t.length > 1200 || /[<>\u0000-\u001f\u007f-\u009f​-‏‪-‮⁠-⁩﻿]/.test(t)) throw new Error('texto inválido: ' + k);
  }
  return Object.fromEntries(CLAVES.map((k) => [k, d[k].replace(/&/g, '&amp;')]));
}

export function aplicar(html, clave, texto) {
  const span = `<span data-legal="prueba">${texto}</span>`;
  if (SPAN.test(html)) return html.replace(SPAN, () => span);
  if (VIEJA[clave]) {
    if (!html.includes(VIEJA[clave])) throw new Error('estructura cambiada: ' + clave);
    return html.replace(VIEJA[clave], () => span);
  }
  const i = html.indexOf(ROTULO[clave]);
  const fin = i < 0 ? -1 : html.indexOf('</p>', i);
  const ini = i < 0 ? -1 : html.lastIndexOf('<p', i);
  if (fin < 0 || ini < 0) throw new Error('estructura cambiada: ' + clave);
  let p = html.slice(ini, fin);
  if (!/^<p>/.test(p)) throw new Error('estructura cambiada: ' + clave);
  p = '<p data-legal="1">' + p.slice(3) + ' ' + span;
  return html.slice(0, ini) + p + html.slice(fin);
}

if (process.argv[1] && process.argv[1].endsWith('legal-prueba-aplicar.mjs')) {
  const carpeta = process.argv[3] || '.';
  const textos = validar(JSON.parse(readFileSync(process.argv[2], 'utf8')));
  const nuevos = {};
  for (const k of Object.keys(ARCHIVOS)) { const ruta = join(carpeta, ARCHIVOS[k]); nuevos[ruta] = aplicar(readFileSync(ruta, 'utf8'), k, textos[k]); }
  let cambiado = 0;
  for (const [ruta, html] of Object.entries(nuevos)) if (readFileSync(ruta, 'utf8') !== html) { writeFileSync(ruta, html); cambiado = 1; }      // los cuatro se calculan antes de escribir: o se actualizan todos o ninguno
  console.log('cambiado=' + cambiado);
}
