#!/usr/bin/env bash
# 30-nov-2026 (cumplimiento legal, condición de Ricardo): el HTML de las zonas bloqueadas de index.html (hero, partners, banner, #precio con su tabla y desplegable, «¿Es como Apollo?») no cambia.
# Compara la huella de cada zona (sin comentarios HTML) con zonas-bloqueadas.sha256. Un cambio que Ricardo apruebe se registra con --actualizar en el mismo commit.
# Uso: bash zonas-bloqueadas-check.sh [index.html]   |   bash zonas-bloqueadas-check.sh --actualizar
set -euo pipefail
cd "$(dirname "$0")"
python3 -I - "${1:-index.html}" "${2:-en/index.html}" <<'PY'
import hashlib, re, sys
arg = sys.argv[1]
# Hero y banner, palabra por palabra en los dos idiomas (decisión de Ricardo, 25-dic-2026). --actualizar NO toca esto: cambiar una frase
# pide otra decisión fechada de Ricardo, escrita aquí junto a la frase nueva.
FIJOS = {
    arg if arg != "--actualizar" else "index.html": (
        '<span class="eyebrow">La plataforma autónoma de ventas</span>',
        '<h1>Un agente de IA que <em>consigue clientes 24/7</em> mientras tú duermes&nbsp;🚀</h1>',
        '<p class="sub">Tu equipo de ventas con IA. Tu agente busca empresas en la web abierta, no en una base de datos comprada. Lee el sitio de cada una y escribe un correo que cita un dato real, con su fuente. Envía a ritmo humano, sin caer en spam, y te avisa solo cuando alguien responde en serio.</p>',
        '<p class="que-es">Conecta tu correo y tu agente arranca solo: prospecta, escribe y envía en tu nombre. Lo haces una vez — no tienes que volver a tocarlo. Todo sale desde tu propio correo, con tu firma y tu marca.</p>',
        '<p class="remate">Pon tus ventas en órbita 🪐 de manera intuitiva 🚀</p>',
        '<p class="grande">🪐 Tu plataforma de agentes de IA más innovadora e inntuitiva ✨</p>',
        '<p class="chica">Agentes que trabajan por ti 24/7, en tu idioma, sin que aprendas nada técnico.</p>',
    ),
    sys.argv[2]: (
        '<span class="eyebrow">The Autonomous Revenue Platform</span>',
        '<h1>An AI agent that <em>wins you customers 24/7</em> while you sleep&nbsp;🚀</h1>',
        '<p class="sub">Your AI Revenue Team. Your agent searches for companies on the open web, not in a purchased database. It reads each company\'s website and writes an email that cites a real fact, with its source. It sends at a human pace, without ending up in spam, and lets you know only when someone replies with genuine interest.</p>',
        '<p class="que-es">Connect your email and your agent starts on its own: it prospects, writes, and sends on your behalf. You do it once — you never have to touch it again. Everything goes out from your own email, with your signature and your brand.</p>',
        '<p class="remate">Put your sales into orbit 🪐 the intuitive way 🚀</p>',
        '<p class="grande">🪐 Your most innovative and inntuitive AI agent platform ✨</p>',
        '<p class="chica">Agents that work for you 24/7, in your language, without you having to learn anything technical.</p>',
    ),
}
html = open("index.html" if arg == "--actualizar" else arg, encoding="utf-8").read()
html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
ZONAS = [("hero", '<header class="hero">', "</header>"), ("apollo", '<section id="apollo">', "</section>"), ("partners", '<section class="partners" id="partners"', "</section>"),
         ("banner", '<div class="banner-marca">', "</section>"), ("precio", '<section id="precio">', "</section>")]
ahora, mal = {}, []
for ruta, frases in FIJOS.items():
    texto = re.sub(r"<!--.*?-->", "", open(ruta, encoding="utf-8").read(), flags=re.S)      # una frase comentada no cuenta
    mal += [f"{ruta}: cambió o falta una frase del hero o del banner: {f[:70]!r}" for f in frases if f not in texto]
for nombre, ini, fin in ZONAS:
    if html.count(ini) != 1:
        mal.append(f"zona {nombre}: se esperaba una sola apertura {ini!r} y hay {html.count(ini)}")
        continue
    a = html.index(ini)
    ahora[nombre] = hashlib.sha256(html[a:html.index(fin, a) + len(fin)].encode()).hexdigest()
if arg == "--actualizar" and not mal:
    open("zonas-bloqueadas.sha256", "w", encoding="utf-8").write("".join(f"{n} {h}\n" for n, h in ahora.items()))
    print("ZONAS_BLOQUEADAS_REGISTRADAS")
    sys.exit(0)
antes = dict(l.split() for l in open("zonas-bloqueadas.sha256", encoding="utf-8"))
mal += [f"zona {n}: cambió respecto de la versión aprobada" for n, h in ahora.items() if antes.get(n) != h]
print("ZONAS_BLOQUEADAS_OK" if not mal else "ZONAS_BLOQUEADAS_FALLA\n" + "\n".join("  - " + m for m in mal))
sys.exit(1 if mal else 0)
PY
