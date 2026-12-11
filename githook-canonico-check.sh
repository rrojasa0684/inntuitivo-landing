#!/usr/bin/env bash
# 11-dic-2026 (parte 7, punto 4): el hook .githooks/commit-msg existe y es la copia canónica (githook-canonico.sha256). El motor tiene el mismo chequeo (ops/hooks-verificar.sh --ci) con el mismo valor;
# que los dos repos lleven la MISMA copia lo comprueba ops/hooks-verificar.sh del motor en cada sesión, deploy y cierre (la CI de un repo no puede leer el otro). Uso: bash githook-canonico-check.sh
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
sha() { if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }
[ -f githook-canonico.sha256 ] || { echo "FALLA: falta githook-canonico.sha256"; exit 1; }
esperado="$(cut -d' ' -f1 githook-canonico.sha256)"
[ "${#esperado}" = 64 ] || { echo "FALLA: githook-canonico.sha256 no trae un SHA-256"; exit 1; }
[ -f .githooks/commit-msg ] || { echo "FALLA: falta .githooks/commit-msg"; exit 1; }
[ "$(sha .githooks/commit-msg)" = "$esperado" ] || { echo "FALLA: .githooks/commit-msg difiere de la copia canónica"; exit 1; }
echo "ok: .githooks/commit-msg es la copia canónica"
