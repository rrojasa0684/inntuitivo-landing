#!/usr/bin/env bash
# Prueba de zonas-bloqueadas-check.sh: falla si se toca cualquier zona bloqueada, y pasa con un cambio fuera de ellas (el pie) o en un comentario (el baseline que escribe el hook).
set -euo pipefail
cd "$(dirname "$0")"
copia="$(mktemp)"; trap 'rm -f "$copia"' EXIT
mutar() {   # mutar <texto-literal> <reemplazo>: escribe en $copia el index.html con la primera aparición cambiada; falla si el texto no está
    python3 -I -c 'import sys; s=open("index.html",encoding="utf-8").read(); a,b,d=sys.argv[1:]; assert a in s, a; open(d,"w",encoding="utf-8").write(s.replace(a,b,1))' "$1" "$2" "$copia"
}
bash zonas-bloqueadas-check.sh index.html >/dev/null || { echo "FALLA: el index.html actual no pasa"; exit 1; }
for caso in '<header class="hero">|<header class="hero"><b>x</b>' '<section id="apollo">|<section id="apollo"><b>x</b>' 'partners/openai.png|partners/otro.png' '<div class="banner-marca">|<div class="banner-marca"><b>x</b>' \
            '<summary>Ver las fuentes</summary>|<summary>Ver fuentes</summary>' 'class="btn btn-primario boton-plan"|class="btn boton-plan"'; do
    mutar "${caso%%|*}" "${caso#*|}"
    if bash zonas-bloqueadas-check.sh "$copia" >/dev/null; then echo "FALLA: no detectó el cambio «${caso%%|*}»"; exit 1; fi
done
for caso in '<footer>|<footer><b>x</b>' '<header class="hero">|<!-- comentario --><header class="hero">'; do
    mutar "${caso%%|*}" "${caso#*|}"
    bash zonas-bloqueadas-check.sh "$copia" >/dev/null || { echo "FALLA: falso positivo con «${caso%%|*}»"; exit 1; }
done
# 25-dic: hero y banner en inglés (segundo argumento), aunque el español no cambie
copia_en="$(mktemp)"; trap 'rm -f "$copia" "$copia_en"' EXIT
for caso in 'while you sleep|while you rest' 'Agents that work for you 24/7|Agents that help you 24/7'; do
    python3 -I -c 'import sys; s=open("en/index.html",encoding="utf-8").read(); a,b,d=sys.argv[1:]; assert a in s, a; open(d,"w",encoding="utf-8").write(s.replace(a,b,1))' "${caso%%|*}" "${caso#*|}" "$copia_en"
    if bash zonas-bloqueadas-check.sh index.html "$copia_en" >/dev/null; then echo "FALLA: no detectó el cambio «${caso%%|*}» en inglés"; exit 1; fi
done
echo "ZONAS_BLOQUEADAS_PRUEBA_OK"
