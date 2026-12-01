#!/usr/bin/env bash
# Candado, 18-sep-2026: la tabla "costo real de hacer outbound" (#activar en
# index.html) cita precios públicos de Apollo, Lusha y Hunter -- una tabla de
# precios desactualizada es PEOR que no tenerla (un visitante que la compara
# contra el precio real y encuentra que mentimos, o que quedamos caros/baratos
# por error, pierde confianza en todo el sitio). Este chequeo no verifica los
# precios en sí (eso requiere a un humano mirando cada página) -- verifica que
# no pasó demasiado tiempo desde la última vez que alguien lo hizo, leyendo la
# marca `precio-competencia-verificado: AAAA-MM-DD` del propio archivo.
#
# Uso: precio-competencia-check.sh [dias_umbral]  (default 90)
# Al reverificar los precios: actualizar la fecha de la marca en index.html
# (buscar "precio-competencia-verificado") al mismo tiempo que cualquier
# cambio en la tabla -- la marca es la fuente de verdad de "cuándo se miró
# por última vez", no un timestamp de git (un commit que solo toca redacción,
# sin tocar el precio, no cuenta como reverificación).
set -euo pipefail

ARCHIVO="precios-competencia.json"  # 1-oct-2026: la fecha vive en este JSON (antes, una marca dentro de index.html)
UMBRAL_DIAS="${1:-90}"

# `|| true` a propósito (18-sep-2026, bug real cazado en otro proyecto con el
# mismo patrón): bajo `set -e`+`pipefail`, un grep sin match dentro de `$(...)`
# mata el script ACÁ MISMO, antes de llegar al `if [ -z "$marca" ]` de abajo --
# el "no hay marca" es un resultado ESPERADO que el script tiene que poder
# reportar, no un fallo que lo aborte en silencio.
marca=$(grep -oE '"verificado": *"[0-9]{4}-[0-9]{2}-[0-9]{2}"' "$ARCHIVO" | head -1 | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' || true)

if [ -z "$marca" ]; then
    echo "::error::No encontré el campo "verificado" (AAAA-MM-DD) en $ARCHIVO -- la tabla de precios de la competencia no tiene fecha de verificación. "
    exit 1
fi

# Portable Mac/Linux (el mismo motivo que chequeo de pruebas en Linux del proyecto del motor):
# `date -d` es GNU, `date -j -f` es BSD/macOS -- se intenta GNU primero, BSD si falla.
epoch_de() { date -d "$1" +%s 2>/dev/null || date -j -f "%Y-%m-%d" "$1" +%s 2>/dev/null; }
if ! fecha_epoch=$(epoch_de "$marca"); then
    echo "::error::La fecha "verificado" $marca no es una fecha válida (AAAA-MM-DD)."
    exit 1
fi

# Formato de precio (1-oct-2026, code review): lo que la página pinta como precio solo puede ser "$" + número. Cualquier otra cosa en el JSON es error.
malos=$(grep -oE '"entrada_mensual": *"[^"]*"' "$ARCHIVO" | grep -vE '"entrada_mensual": *"\$[0-9]+(\.[0-9]{1,2})?"$' || true)
if [ -n "$malos" ]; then
    echo "::error::precios-competencia.json: entrada_mensual con formato inválido (solo \$ + número): $malos"
    exit 1
fi

hoy_epoch=$(epoch_de "$(date -u +%Y-%m-%d)")      # 30-nov: la fecha la escribe un robot en UTC; con la hora local de Costa Rica se veía «en el futuro» desde las 18:00
dias_pasados=$(( (hoy_epoch - fecha_epoch) / 86400 ))

if [ "$dias_pasados" -lt 0 ]; then
    echo "::error::La fecha "verificado" $marca está en el futuro -- ¿typo?"
    exit 1
fi

if [ "$dias_pasados" -gt "$UMBRAL_DIAS" ]; then
    echo "::error::La tabla de precios de la competencia (#activar en $ARCHIVO) se verificó por última vez hace $dias_pasados días (umbral: $UMBRAL_DIAS) -- $marca. Revisá apollo.io/pricing, lusha.com/pricing y hunter.io/pricing de nuevo, actualizá los números que cambiaron, y actualizá "verificado" a la fecha de hoy."
    exit 1
fi

echo "PRECIO_COMPETENCIA_VIGENTE_OK -- verificado hace $dias_pasados días ($marca), dentro del umbral de $UMBRAL_DIAS."
