#!/usr/bin/env bash
# 11-dic-2026 (parte 7, punto 4): el hook .githooks/commit-msg y, después de «instalar», su lista .githooks/rutas-criticas.txt existen y son la copia canónica (githook-canonico.sha256: una línea «<sha256>  <ruta>» por archivo).
# El motor tiene el mismo chequeo (ops/hooks-verificar.sh --ci); que los dos repos lleven la MISMA copia lo comprueba ops/hooks-verificar.sh del motor en cada sesión, deploy y cierre (la CI de un repo no puede leer el otro).
# Solo `ops/actualizar-lista-critica.sh` del motor cambia estos archivos y su copia canónica. Uso: bash githook-canonico-check.sh
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
sha() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }
[ -f githook-canonico.sha256 ] || { echo "FALLA: falta githook-canonico.sha256"; exit 1; }
grep -q '  \.githooks/commit-msg$' githook-canonico.sha256 || { echo "FALLA: githook-canonico.sha256 no trae el SHA-256 de .githooks/commit-msg"; exit 1; }
if [ -n "$(git log HEAD --diff-filter=A --format=%H -1 -- .githooks/rutas-criticas.txt 2>/dev/null)" ]; then      # 11-dic (parte 8): la lista estuvo instalada alguna vez en la historia: la copia canónica no puede quitarle su línea (bajada de versión coherente)
    grep -q '  \.githooks/rutas-criticas\.txt$' githook-canonico.sha256 || { echo "FALLA: githook-canonico.sha256 no trae el SHA-256 de .githooks/rutas-criticas.txt (la lista estuvo instalada)"; exit 1; }
fi
mal=0
enlace() { local p="." c; for c in $(printf '%s' "$1" | tr '/' ' '); do p="$p/$c"; [ ! -L "$p" ] || return 0; done; return 1; }      # 11-dic (parte 8): un enlace simbólico (o una carpeta que lo es) con el contenido correcto no vale
while read -r esperado ruta _ || [ -n "$esperado" ]; do      # 11-dic (parte 8): también la última línea cuando el archivo no termina en salto de línea
    [ -n "$esperado" ] || continue
    [ "${#esperado}" = 64 ] && [ -z "$(printf '%s' "$esperado" | tr -d '0-9a-f')" ] || { echo "FALLA: githook-canonico.sha256 trae algo que no es un SHA-256"; mal=1; continue; }
    case "$ruta" in ""|/*|*..*|*[!A-Za-z0-9_./-]*) echo "FALLA: githook-canonico.sha256 trae una ruta no válida"; mal=1; continue ;; esac
    ! enlace "$ruta" || { echo "FALLA: $ruta es un enlace simbólico (o está dentro de uno), no el archivo"; mal=1; continue; }
    [ -f "$ruta" ] || { echo "FALLA: falta $ruta"; mal=1; continue; }
    [ "$(sha "$ruta")" = "$esperado" ] || { echo "FALLA: $ruta difiere de la copia canónica"; mal=1; }
done < githook-canonico.sha256
[ "$mal" = 0 ] || exit 1
echo "ok: el hook y su lista son la copia canónica"
