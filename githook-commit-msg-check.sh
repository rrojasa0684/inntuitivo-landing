#!/usr/bin/env bash
# Prueba el hook commit-msg en un repo temporal: con la línea (pasa), «ninguna — porque ...» (pasa), sin la línea (rechaza), «ninguna» sin causa (rechaza) y un merge (pasa).
# Salida: OK/FALLA por caso y GITHOOK_COMMIT_MSG_OK; exit 1 si alguno falla.
set -uo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; HOOK="$D/commit-msg"; [ -f "$HOOK" ] || HOOK="$D/.githooks/commit-msg"
T="$(mktemp -d)"; trap 'find "$T" -depth -delete' EXIT; fallos=0
g() { git -C "$T" -c user.name=t -c user.email=t@t.test "$@"; }
git -C "$T" init -q -b main; mkdir "$T/.githooks"; cp "$HOOK" "$T/.githooks/commit-msg"; chmod +x "$T/.githooks/commit-msg"; [ ! -f "$(dirname "$HOOK")/rutas-criticas.txt" ] || cp "$(dirname "$HOOK")/rutas-criticas.txt" "$T/.githooks/rutas-criticas.txt"      # (11-dic) desde que la lista vive en su archivo, el hook la lee de al lado
n=0; nuevo() { n=$((n+1)); echo "$n" > "$T/f$n"; g add "f$n"; }
nuevo_doc() { n=$((n+1)); echo "$n" > "$T/d$n.md"; g add "d$n.md"; }
prepara=nuevo
g config core.hooksPath .githooks
pasa()    { $prepara; if g commit -q -m "$2" >/dev/null 2>"$T/e"; then echo "OK   $1"; else echo "FALLA $1: se rechazó: $(head -c 150 "$T/e")"; fallos=$((fallos+1)); fi; }
rechaza() { $prepara; if g commit -q -m "$2" >/dev/null 2>"$T/e"; then echo "FALLA $1: pasó y debía rechazarse"; fallos=$((fallos+1)); elif grep -q "COMMIT RECHAZADO" "$T/e"; then echo "OK   $1"; else echo "FALLA $1: falló pero no por el hook"; fallos=$((fallos+1)); fi; g reset -q 2>/dev/null; }
mkdir -p "$T/out"; printf '%s\n' "VERIFY OK" > "$T/out/chequeos.log"; touch -t 203001010000 "$T/out/chequeos.log"      # posterior a los archivos que cada caso crea
pasa    "con la línea Verificado y su log" "feat: x

Verificado: out/chequeos.log (48 s)

Co-Authored-By: a <a@a.test>"
rechaza "código sin log citado (hasta el 8-dic pasaba)" "feat: x

Verificado: verify (12 tests dirigidos ok, 48 s)"
prepara=nuevo_doc
pasa    "ninguna — porque ..." "docs: y

Verificado: ninguna — porque solo cambia un documento"
prepara=nuevo
rechaza "sin la línea" "feat: z"
rechaza "ninguna sin causa" "feat: z

Verificado: ninguna"
rechaza "asunto que empieza con Merge pero no es un merge" "Merge de cosas varias"
NINGUNA="feat: z

Verificado: ninguna — porque no se corrió nada"
rechaza "ninguna con un archivo de código" "$NINGUNA"
mixto() { nuevo_doc; nuevo; }; prepara=mixto
rechaza "ninguna con documento y código juntos" "$NINGUNA"
rechaza "Ninguna con mayúscula y código" "feat: z

Verificado:  Ninguna — porque no se corrió nada"
en_docs() { n=$((n+1)); mkdir -p "$T/docs"; echo "$n" > "$T/docs/f$n.txt"; g add "docs/f$n.txt"; }; prepara=en_docs
pasa    "ninguna con un archivo bajo docs/" "$NINGUNA"
movido() { nuevo; g -c core.hooksPath=/dev/null commit -q -m base; mkdir -p "$T/docs"; g mv "f$n" "docs/m$n"; }; prepara=movido
rechaza "ninguna al mover código a docs/" "$NINGUNA"
prepara=nuevo
rechaza "«ninguno» con código" "feat: z

Verificado: ninguno — porque no se corrió nada"
rechaza "NINGUNA en mayúsculas con código" "feat: z

Verificado: NINGUNA — porque no se corrió nada"
# 27-nov (Ricardo): «sin comprobar» y «no aplica», en cualquier mayúscula, igual que «ninguna»: nunca con código, sí en documentos
for sello in "sin comprobar" "Sin comprobar" "SIN COMPROBAR — porque no hubo tiempo" "sin  comprobar" "no aplica" "No Aplica" "NO APLICA — porque es chico"; do
    prepara=nuevo;     rechaza "«${sello}» con código"     "feat: z

Verificado: ${sello}"
    prepara=mixto;     rechaza "«${sello}» con documento y código" "feat: z

Verificado: ${sello}"
    prepara=nuevo_doc; pasa    "«${sello}» solo documentos" "docs: z

Verificado: ${sello}"
done
prepara=nuevo
pasa    "una comprobación real que menciona «no aplica» más adelante" "feat: z

Verificado: out/chequeos.log; el recorrido no aplica"
# un log verde de otro código (más viejo que el commit) no vale
mkdir -p "$T/out"; echo "421 passed in 1.00s" > "$T/out/viejo.log"; touch -t 202001010000 "$T/out/viejo.log"
rechaza "cita un log verde más viejo que el commit" "feat: z

Verificado: out/viejo.log (421 passed)"
echo "421 passed in 1.00s" > "$T/out/nuevo.log"; touch -t 203001010000 "$T/out/nuevo.log"
pasa    "cita un log verde posterior al commit" "feat: z

Verificado: out/nuevo.log (421 passed)"
# 8-dic: una verify de un diff vacío no verifica, y un test listado como «fuera:» no se volvió a correr
echo "VERIFY OK: diff vacío, nada que verificar (0 s)" > "$T/out/vacio.log"; touch -t 203001010000 "$T/out/vacio.log"
rechaza "una verify de un diff vacío" "feat: z

Verificado: out/vacio.log"
printf '%s\n' "FAILED tests/test_x.py::t" "1 failed in 1.00s" > "$T/out/rojo1.log"; touch -t 202901010000 "$T/out/rojo1.log"
printf '%s\n' "  fuera: tests/test_x.py" "VERIFY OK" > "$T/out/fuera.log"; touch -t 203001010000 "$T/out/fuera.log"
rechaza "la verde posterior solo lo lista como «fuera»" "feat: z

Verificado: out/rojo1.log (1 failed), out/fuera.log"
# merge y enmiendas: los commits de preparación van sin hooks (core.hooksPath apagado solo para ellos)
sg() { g -c core.hooksPath=/dev/null "$@"; }
nuevo; sg commit -q -m base-codigo
if g commit -q --amend -m "$NINGUNA" >/dev/null 2>"$T/e"; then echo "FALLA enmienda con «ninguna» sobre un commit de código: pasó"; fallos=$((fallos+1)); elif grep -q "COMMIT RECHAZADO" "$T/e"; then echo "OK   enmienda con «ninguna» sobre un commit de código"; else echo "FALLA enmienda de código: falló pero no por el hook"; fallos=$((fallos+1)); fi
nuevo_doc; sg commit -q -m base-documento
if g commit -q --amend -m "$NINGUNA" >/dev/null 2>"$T/e"; then echo "OK   enmienda con «ninguna» sobre un commit de documentos"; else echo "FALLA enmienda de documentos: $(head -c 150 "$T/e")"; fallos=$((fallos+1)); fi
sg checkout -q -b rama; nuevo; sg commit -q -m base; sg checkout -q main; nuevo; sg commit -q -m otro
if g merge -q --no-ff rama >/dev/null 2>"$T/e"; then echo "OK   merge sin la línea (exento)"; else echo "FALLA merge: $(head -c 150 "$T/e")"; fallos=$((fallos+1)); fi
[ "$fallos" -eq 0 ] && echo "GITHOOK_COMMIT_MSG_OK" || { echo "GITHOOK_COMMIT_MSG_FALLA ($fallos)"; exit 1; }
