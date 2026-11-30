#!/usr/bin/env bash
# 30-nov-2026 (cumplimiento legal, condición de Ricardo): el HTML de las zonas bloqueadas de index.html (hero, partners, banner, #precio con su tabla y desplegable, «¿Es como Apollo?») no cambia.
# Compara la huella de cada zona (sin comentarios HTML) con zonas-bloqueadas.sha256. Un cambio que Ricardo apruebe se registra con --actualizar en el mismo commit.
# Uso: bash zonas-bloqueadas-check.sh [index.html]   |   bash zonas-bloqueadas-check.sh --actualizar
set -euo pipefail
cd "$(dirname "$0")"
python3 -I - "${1:-index.html}" <<'PY'
import hashlib, re, sys
arg = sys.argv[1]
html = open("index.html" if arg == "--actualizar" else arg, encoding="utf-8").read()
html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
ZONAS = [("hero", '<header class="hero">', "</header>"), ("apollo", '<section id="apollo">', "</section>"), ("partners", '<section class="partners" id="partners"', "</section>"),
         ("banner", '<div class="banner-marca">', "</section>"), ("precio", '<section id="precio">', "</section>")]
ahora, mal = {}, []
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
