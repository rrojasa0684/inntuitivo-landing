#!/usr/bin/env bash
# 2-dic-2026: pruebas del generador y del chequeo sin Spanglish. Incluye una página con Spanglish a propósito que DEBE fallar, y la detección de idioma de la primera visita.
set -uo pipefail
cd "$(dirname "$0")"
fallos=0
python3 -B -m unittest ops/i18n/test_i18n.py 2>&1 | tail -n 4 || true
python3 -B -m unittest ops/i18n/test_i18n.py >/dev/null 2>&1 || fallos=$((fallos+1))
node ops/i18n/idioma-prueba.mjs || fallos=$((fallos+1))
[ "$fallos" -eq 0 ] && echo "I18N_PRUEBA_OK" || { echo "I18N_PRUEBA_FALLA ($fallos)"; exit 1; }
