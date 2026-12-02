#!/usr/bin/env bash
# 2-dic-2026 (Ricardo, landing bilingüe): chequeo «sin Spanglish» de las dos versiones. Falla si falta un par es/en, si hay texto del otro idioma fuera de los nombres
# propios (ops/i18n/permitidos.json), si falta el selector o los hreflang, si en/ no coincide con lo que genera el catálogo, si una zona bloqueada cambia más que el
# texto en inglés o si cambia un color de marca en en/. No usa red ni el modelo (la traducción es `python3 ops/i18n/i18n.py traducir`, aparte).
# Uso: bash i18n-check.sh
set -uo pipefail
cd "$(dirname "$0")"
fallos=0
python3 ops/i18n/i18n.py check || fallos=$((fallos+1))
bash colores-marca-check.sh en || fallos=$((fallos+1))
[ "$fallos" -eq 0 ] && echo "I18N_CHEQUEO_OK" || { echo "I18N_CHEQUEO_FALLA ($fallos)"; exit 1; }
