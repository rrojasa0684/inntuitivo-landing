#!/usr/bin/env bash
# Prueba de limpiar-playwright-cli.sh: borra la carpeta sin versionar, se niega si algo de ella está versionado y no toca nada más.
set -euo pipefail
aqui="$(cd "$(dirname "$0")" && pwd)"
d="$(mktemp -d)"; trap 'find "$d" -depth -delete' EXIT
git -C "$d" init -q
mkdir -p "$d/.playwright-cli/sub" && echo x > "$d/.playwright-cli/sub/a.png" && echo y > "$d/.playwright-cli/b.yml" && echo z > "$d/index.html"
bash "$aqui/limpiar-playwright-cli.sh" "$d" | grep -q "borrada" || { echo "FALLA: no borró"; exit 1; }
[ ! -e "$d/.playwright-cli" ] || { echo "FALLA: la carpeta sigue"; exit 1; }
[ -f "$d/index.html" ] || { echo "FALLA: tocó otro archivo"; exit 1; }
bash "$aqui/limpiar-playwright-cli.sh" "$d" | grep -q "no hay" || { echo "FALLA: no es idempotente"; exit 1; }
mkdir -p "$d/.playwright-cli" && echo v > "$d/.playwright-cli/versionado.txt" && git -C "$d" add -f .playwright-cli/versionado.txt
if bash "$aqui/limpiar-playwright-cli.sh" "$d" 2>/dev/null; then echo "FALLA: borró algo versionado"; exit 1; fi
[ -f "$d/.playwright-cli/versionado.txt" ] || { echo "FALLA: perdió un archivo versionado"; exit 1; }
# 2-dic: una raíz que no es repo git no se limpia (no se puede comprobar qué está versionado)
n="$(mktemp -d)"; trap 'find "$d" "$n" -depth -delete' EXIT
mkdir -p "$n/.playwright-cli" && echo q > "$n/.playwright-cli/c.png"
if bash "$aqui/limpiar-playwright-cli.sh" "$n" 2>/dev/null; then echo "FALLA: borró en un directorio que no es repo"; exit 1; fi
[ -f "$n/.playwright-cli/c.png" ] || { echo "FALLA: perdió un archivo fuera de un repo"; exit 1; }
echo "LIMPIAR_PLAYWRIGHT_CLI_PRUEBA_OK"
