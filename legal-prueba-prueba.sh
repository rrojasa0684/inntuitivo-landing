#!/usr/bin/env bash
# Prueba de la publicación del texto legal de la prueba que envía (legal-prueba-aplicar.mjs, legal-prueba-catalogo.py, legal-prueba-publicar.sh) sobre COPIAS de la landing y un «origin» local:
# aplica, es idempotente, reemplaza un texto nuevo, rechaza texto con HTML, invisibles o JSON incompleto sin tocar nada, y el flujo completo deja i18n.py check y textos-actuales-check.sh en verde,
# con la página en inglés generada desde el catálogo; una página de estructura cambiada deja el publicador en rojo. Los textos de legal-prueba-prueba.json son los de la propuesta aprobada en el motor.
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
falla() { echo "FALLO la prueba: $1"; exit 1; }
REAL="$AQUI/legal-prueba-prueba.json"
json() { local r="relleno relleno relleno relleno relleno relleno relleno relleno"; printf '{"terminos_es":"%s %s.","terminos_en":"%s %s.","privacidad_es":"%s %s.","privacidad_en":"%s %s."}' "$1" "$r" "$1" "$r" "$1" "$r" "$1" "$r"; }

# 1. aplicar.mjs sobre las dos páginas en español
d="$TMP/a"; mkdir -p "$d"; cp "$AQUI/terminos.html" "$AQUI/privacidad.html" "$d/"; json "Texto A" > "$d/n.json"
[ "$(node "$AQUI/legal-prueba-aplicar.mjs" "$d/n.json" "$d")" = "cambiado=1" ] || falla "debía cambiar"
for f in terminos.html privacidad.html; do grep -q 'data-legal="prueba">Texto A' "$d/$f" || falla "falta el texto en $f"; done
grep -q "Durante la prueba no se envía ningún correo" "$d/terminos.html" && falla "la frase vieja sigue"
[ "$(node "$AQUI/legal-prueba-aplicar.mjs" "$d/n.json" "$d")" = "cambiado=0" ] || falla "una segunda pasada debía dejarlo igual"
[ "$(grep -o 'data-legal="prueba"' "$d/privacidad.html" | wc -l | tr -d ' ')" = 1 ] || falla "el span se duplicó"
json "Texto B" > "$d/n2.json"
[ "$(node "$AQUI/legal-prueba-aplicar.mjs" "$d/n2.json" "$d")" = "cambiado=1" ] && grep -q 'prueba">Texto B' "$d/terminos.html" && ! grep -q "Texto A" "$d/terminos.html" || falla "un texto nuevo debía reemplazar al anterior"
echo "ok: aplica, idempotente y reemplaza"

# 2. rechazos sin tocar nada
d="$TMP/b"; mkdir -p "$d"; cp "$AQUI/terminos.html" "$AQUI/privacidad.html" "$d/"; antes="$(cat "$d"/*.html | shasum)"
json "Texto <b>malo</b>" > "$d/n.json"; node "$AQUI/legal-prueba-aplicar.mjs" "$d/n.json" "$d" >/dev/null 2>&1 && falla "un texto con HTML debía rechazarse"
json "Texto con$(printf '\xe2\x80\xae')bidi" > "$d/n.json"; node "$AQUI/legal-prueba-aplicar.mjs" "$d/n.json" "$d" >/dev/null 2>&1 && falla "un texto con caracteres de dirección o invisibles debía rechazarse"
echo '{"terminos_es":"corto"}' > "$d/n.json"; node "$AQUI/legal-prueba-aplicar.mjs" "$d/n.json" "$d" >/dev/null 2>&1 && falla "un JSON incompleto debía rechazarse"
[ "$antes" = "$(cat "$d"/*.html | shasum)" ] || falla "un rechazo no debía tocar ningún archivo"
echo "ok: rechaza texto con HTML, invisibles y JSON incompleto sin tocar nada"

# 3. flujo completo sobre una copia de la landing con su origin
d="$TMP/c"; mkdir -p "$d"; git init -q --bare -b main "$d/origin.git"; git clone -q "$d/origin.git" "$d/sem" 2>/dev/null
rsync -a --exclude node_modules --exclude .git "$AQUI/" "$d/sem/"
# la copia base parte SIEMPRE de «sin publicar», aunque la landing real ya lleve el texto (esta prueba corre en cada pasada del cron, sobre la landing publicada): se quita el span y se vuelve a la frase vieja
for f in terminos.html privacidad.html; do
    sed -E -e 's#<span data-legal="prueba">[^<]*</span>#Durante la prueba no se envía ningún correo.#' -e 's#<p data-legal="1">#<p>#' "$d/sem/$f" > "$d/sem/$f.nuevo"; mv "$d/sem/$f.nuevo" "$d/sem/$f"
done
# privacidad: el span iba tras un espacio dentro del párrafo, no con la frase de los términos
sed -E -e 's# Durante la prueba no se envía ningún correo\.</p>#</p>#' "$d/sem/privacidad.html" > "$d/sem/p.nuevo"; mv "$d/sem/p.nuevo" "$d/sem/privacidad.html"
rm -f "$d/sem/en/terminos.html" "$d/sem/en/privacidad.html"
( cd "$d/sem" && python3 ops/i18n/i18n.py build >/dev/null )
( cd "$d/sem" && git checkout -q -b main && git add -A && git commit -q -m base && git push -q origin main )
( cd "$d/sem" && : > "$d/salida" && GITHUB_OUTPUT="$d/salida" bash legal-prueba-publicar.sh "$REAL" >/dev/null ) && grep -q publicado=1 "$d/salida" || falla "debía publicar"
git -C "$d/origin.git" show main:terminos.html | grep -q 'data-legal="prueba"' || falla "origin sin el texto en terminos.html"
git -C "$d/origin.git" show main:en/terminos.html | grep -q 'data-legal="prueba">During the trial' || falla "la página en inglés no trae el texto en inglés"
( cd "$d/sem" && git fetch -q origin main && git reset -q --hard origin/main && python3 ops/i18n/i18n.py check | grep -q I18N_OK && bash textos-actuales-check.sh | grep -q TEXTOS_ACTUALES_OK ) || falla "i18n check o textos-actuales en rojo con el texto publicado"
n="$(git -C "$d/origin.git" rev-list --count main)"
( cd "$d/sem" && : > "$d/salida2" && GITHUB_OUTPUT="$d/salida2" bash legal-prueba-publicar.sh "$REAL" >/dev/null )
[ "$(git -C "$d/origin.git" rev-list --count main)" = "$n" ] && ! grep -q publicado "$d/salida2" || falla "sin cambios no debía commitear"
echo "ok: el flujo completo publica una vez, deja i18n y textos en verde, y luego no hace nada"

# 4. estructura cambiada: rojo
( cd "$d/sem" && printf '<p>sin span ni frase vieja</p>' > terminos.html && git add -A && git commit -q -m roto && git push -q origin main )
sed 's/"terminos_es":"/"terminos_es":"Otro texto distinto de prueba. /' "$REAL" > "$d/n3.json"
( cd "$d/sem" && bash legal-prueba-publicar.sh "$d/n3.json" >/dev/null 2>&1 ) && falla "una estructura cambiada debía dejar el publicador en rojo"
echo "ok: estructura cambiada = rojo"
echo "TODO OK"
