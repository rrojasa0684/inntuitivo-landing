#!/usr/bin/env bash
# Prueba de colores-marca-check.sh: falla con un cambio de color de marca (incluido el de la corrida C) y pasa con cambios que no son de marca (texto, comentarios, un color ajeno).
set -euo pipefail
cd "$(dirname "$0")"
d="$(mktemp -d)"; trap 'rm -rf "$d"' EXIT
bash colores-marca-check.sh . >/dev/null || { echo "FALLA: las páginas actuales no pasan"; exit 1; }
mutar() {   # mutar <archivo> <texto-literal> <reemplazo>: copia todas las páginas a $d y cambia la primera aparición; falla si el texto no está
    cp ./*.html "$d"/
    python3 -I -c 'import sys; f,a,b,d=sys.argv[1:]; s=open(f,encoding="utf-8").read(); assert a in s, a; open(d+"/"+f,"w",encoding="utf-8").write(s.replace(a,b,1))' "$1" "$2" "$3" "$d"
}
for caso in 'onboarding.html|h1 em{font-style:normal;background:var(--gradiente);-webkit-background-clip:text;background-clip:text;color:transparent}|h1 em{font-style:normal;color:var(--rosa-claro)}' \
            'onboarding.html|--rosa-claro:#FF6E92|--rosa-claro:#FF0000' 'index.html|--gradiente:linear-gradient(135deg,#DE0540 0%,#452774 100%)|--gradiente:linear-gradient(135deg,#DE0540 0%,#000000 100%)'; do
    IFS='|' read -r f a b <<<"$caso"; mutar "$f" "$a" "$b"
    if bash colores-marca-check.sh "$d" >/dev/null; then echo "FALLA: no detectó el cambio en $f: $a"; exit 1; fi
done
for caso in 'onboarding.html|<body|<!-- nota --><body' 'privacidad.html|<h1|<h1 data-x="1"'; do
    IFS='|' read -r f a b <<<"$caso"; mutar "$f" "$a" "$b"
    bash colores-marca-check.sh "$d" >/dev/null || { echo "FALLA: falso positivo con $f: $a"; exit 1; }
done
echo "COLORES_MARCA_PRUEBA_OK"
