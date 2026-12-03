#!/usr/bin/env bash
# Limpieza versionada de .playwright-cli/ (2-dic-2026): la carpeta de trabajo de Playwright CLI no se versiona (.gitignore) y se borra con este guion, no con un rm suelto.
# Solo archivos y carpetas vacías debajo de .playwright-cli/ en la raíz del repo; se niega si algo de esa carpeta está versionado. Uso: bash limpiar-playwright-cli.sh [raiz]
set -euo pipefail
raiz="${1:-$(git rev-parse --show-toplevel)}"
cd "$raiz"
d=.playwright-cli
[ -d "$d" ] || { echo "LIMPIEZA: no hay $d"; exit 0; }
git -C "$raiz" rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "LIMPIEZA ABORTADA: $raiz no es un repo git, no se puede comprobar qué está versionado" >&2; exit 1; }
[ -z "$(git ls-files -- "$d")" ] || { echo "LIMPIEZA ABORTADA: $d tiene archivos versionados" >&2; exit 1; }
find "$d" -type f -delete
find "$d" -depth -type d -empty -delete
echo "LIMPIEZA: $d borrada"
