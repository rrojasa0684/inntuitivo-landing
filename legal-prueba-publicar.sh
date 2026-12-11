#!/usr/bin/env bash
# 11-dic-2026 (parte 7): publica en el HTML estático de términos y privacidad el texto legal de la prueba que envía, ya validado en nuevo.json (lo sirve el motor solo tras la decisión «publicar»).
# Pasos: (1) legal-prueba-aplicar.mjs escribe el texto en las páginas en español; (2) legal-prueba-catalogo.py agrega al catálogo i18n el par es->en de esos dos párrafos y regenera en/ con i18n.py build;
# (3) i18n.py check tiene que dar OK (si no, termina en ROJO y no publica nada). Idempotente como datos-plan-limite-publicar.sh: se pone al día con main y, si no cambió nada, termina en verde SIN commit;
# si otro push gana la carrera, un rebase y un solo reintento. Si node o python FALLAN (texto inválido, página de estructura cambiada) el script sale en rojo: nunca un verde «sin cambios».
# Salida: publicado=1 en $GITHUB_OUTPUT solo si hizo push. Uso: bash legal-prueba-publicar.sh [nuevo.json]   (remoto «origin», rama main)
set -euo pipefail
NUEVO="${1:-nuevo.json}"
SALIDA="${GITHUB_OUTPUT:-/dev/null}"
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cp "$NUEVO" "${TMPDIR:-/tmp}/legal-prueba-nuevo.$$.json"; NUEVO="${TMPDIR:-/tmp}/legal-prueba-nuevo.$$.json"; trap 'rm -f "$NUEVO"' EXIT

git fetch -q origin main
git merge --ff-only -q origin/main 2>/dev/null || git reset -q --hard origin/main
aplicar() {      # 0 = quedó algo por publicar, 1 = ya coincidía
    node "$AQUI/legal-prueba-aplicar.mjs" "$NUEVO" >/dev/null || { echo "FALLA: legal-prueba-aplicar.mjs no pudo aplicar el texto (ver arriba)." >&2; exit 1; }
    python3 "$AQUI/legal-prueba-catalogo.py" "$NUEVO" "$AQUI" >/dev/null || { echo "FALLA: legal-prueba-catalogo.py no pudo actualizar el catálogo (ver arriba)." >&2; exit 1; }
    [ -n "$(git status --porcelain --untracked-files=no)" ] || return 1
    python3 "$AQUI/ops/i18n/i18n.py" check >/dev/null || { echo "FALLA: i18n.py check en rojo con el texto nuevo: no se publica nada." >&2; git checkout -q -- . ; exit 1; }
}
aplicar || { echo "Sin cambios: el texto legal ya está publicado."; exit 0; }

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
confirmar() { git add -u; git commit -q -m "chore: texto legal de la prueba que envía publicado desde el motor ($(date -u +%F))"; }
confirmar
if ! git pull --rebase -q origin main 2>/dev/null; then
    git rebase --abort 2>/dev/null || true
    git fetch -q origin main; git reset -q --hard origin/main
    aplicar || { echo "Otra corrida ya publicó el texto: nada que publicar."; exit 0; }
    confirmar
fi
if ! git push -q origin HEAD:main 2>/dev/null; then
    sleep 5
    git pull --rebase -q origin main || { echo "FALLA: el rebase del reintento no pudo." >&2; exit 1; }
    git push -q origin HEAD:main || { echo "FALLA: el push del reintento no pudo." >&2; exit 1; }
fi
echo "publicado=1" >> "$SALIDA"
echo "Publicado el texto legal de la prueba."
