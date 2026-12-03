// Capturas de todas las páginas en los dos idiomas a 390 y 1280 (revisión visual de la fase 1 de i18n, 2-dic-2026).
// SOLO contra archivos locales: se sirve la carpeta del repo y se bloquea toda petición a otro dominio (nunca toca producción).
// Uso: node ops/i18n/capturas.mjs <carpeta-de-salida>
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
import { join, extname } from 'node:path';

const salida = process.argv[2];
if (!salida) { console.error('Uso: node ops/i18n/capturas.mjs <carpeta-de-salida>'); process.exit(2); }
mkdirSync(salida, { recursive: true });
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.json': 'application/json', '.svg': 'image/svg+xml', '.ico': 'image/x-icon' };
const srv = createServer((req, res) => {
  let p = decodeURIComponent(req.url.split('?')[0]);
  let f = join(process.cwd(), p);
  if (existsSync(f) && statSync(f).isDirectory()) f = join(f, 'index.html');
  if (!existsSync(f)) { res.writeHead(404, { 'content-type': tipos['.html'] }); res.end(readFileSync('404.html')); return; }
  res.writeHead(200, { 'content-type': tipos[extname(f)] || 'application/octet-stream' });
  res.end(readFileSync(f));
}).listen(0);
const puerto = srv.address().port;
const paginas = ['', 'onboarding.html', 'cancelar.html', 'borrar.html', 'privacidad.html', 'terminos.html', 'zz-no-existe.html'];
const navegador = await chromium.launch();
for (const lang of ['es', 'en']) {
  for (const [ancho, alto] of [[390, 844], [1280, 800]]) {
    const ctx = await navegador.newContext({ viewport: { width: ancho, height: alto } });
    await ctx.route('**/*', (r) => (new URL(r.request().url()).hostname === '127.0.0.1' ? r.continue() : r.abort()));
    for (const p of paginas) {
      const page = await ctx.newPage();
      const ruta = (lang === 'en' ? '/en/' : '/') + p;
      await page.goto(`http://127.0.0.1:${puerto}${ruta}`, { waitUntil: 'load' });
      await page.waitForTimeout(600);
      // las secciones que aparecen al desplazarse (IntersectionObserver) salían en blanco: se recorre la página entera antes de capturar
      const alto = await page.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0; y < alto; y += 500) { await page.evaluate((v) => window.scrollTo(0, v), y); await page.waitForTimeout(120); }
      await page.evaluate(() => window.scrollTo(0, 0));
      await page.waitForTimeout(400);
      const nombre = `${lang}-${p ? p.replace('.html', '') : 'portada'}-${ancho}.png`;
      // en tramos de 1600 px de alto: una imagen de 20 000 px no se puede revisar
      const total = await page.evaluate(() => document.documentElement.scrollHeight);
      for (let y = 0, i = 1; y < total; y += 1600, i++) {
        await page.screenshot({ path: join(salida, nombre.replace('.png', `-t${String(i).padStart(2, '0')}.png`)), fullPage: true, clip: { x: 0, y, width: ancho, height: Math.min(1600, total - y) } });
      }
      const lh = await page.evaluate(() => ({ lang: document.documentElement.lang, h: document.documentElement.scrollWidth, w: window.innerWidth }));
      if (lh.h > lh.w + 1) console.log(`DESBORDE horizontal: ${nombre} (${lh.h} > ${lh.w})`);
      await page.close();
    }
    await ctx.close();
  }
}
await navegador.close();
srv.close();
console.log('CAPTURAS_OK', salida);
