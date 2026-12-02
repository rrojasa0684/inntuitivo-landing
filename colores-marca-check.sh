#!/usr/bin/env bash
# 1-dic-2026 (Ricardo): los colores de marca no cambian sin una decisión registrada. La corrida C cambió el degradado del título de onboarding a rosa plano sin que nadie lo pidiera.
# Huella por página de (a) toda variable CSS declarada (--gradiente, --rosa-claro, --ok, --alerta, etc.) y (b) toda regla CSS que usa var(--gradiente) o var(--rosa...).
# Se compara con colores-marca.sha256. Un cambio que Ricardo apruebe se registra con --actualizar en el mismo commit, citando su decisión.
# Uso: bash colores-marca-check.sh [carpeta-con-las-páginas]   |   bash colores-marca-check.sh --actualizar
set -euo pipefail
cd "$(dirname "$0")"
python3 -I - "${1:-.}" <<'PY'
import hashlib, os, re, sys
arg = sys.argv[1]
carpeta = "." if arg == "--actualizar" else arg
PAGINAS = ["index.html", "onboarding.html", "borrar.html", "cancelar.html", "privacidad.html", "terminos.html", "404.html"]
def huella(html):
    css = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    css = "".join(re.findall(r"<style[^>]*>(.*?)</style>", css, flags=re.S))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    partes = [f"{n.strip()}:{v.strip()}" for n, v in re.findall(r"(--[\w-]+)\s*:\s*([^;}]+)", css)]
    for sel, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if re.search(r"var\(--(gradiente|rosa)", cuerpo):
            partes.append(sel.strip() + "{" + cuerpo.strip() + "}")
    return hashlib.sha256("\n".join(sorted(partes)).encode()).hexdigest(), len(partes)
ahora, mal = {}, []
for p in PAGINAS:
    ruta = os.path.join(carpeta, p)
    if not os.path.exists(ruta):
        mal.append(f"{p}: no existe")
        continue
    h, n = huella(open(ruta, encoding="utf-8").read())
    if n == 0 and p != "404.html":
        mal.append(f"{p}: no se encontró ningún color de marca que vigilar")
    ahora[p] = h
if arg == "--actualizar" and not mal:
    open("colores-marca.sha256", "w", encoding="utf-8").write("".join(f"{p} {h}\n" for p, h in ahora.items()))
    print("COLORES_MARCA_REGISTRADOS")
    sys.exit(0)
antes = dict(l.split() for l in open("colores-marca.sha256", encoding="utf-8"))
mal += [f"{p}: un color de marca cambió respecto de la decisión registrada de Ricardo" for p, h in ahora.items() if antes.get(p) != h]
print("COLORES_MARCA_OK" if not mal else "COLORES_MARCA_FALLA\n" + "\n".join("  - " + m for m in mal))
sys.exit(1 if mal else 0)
PY
