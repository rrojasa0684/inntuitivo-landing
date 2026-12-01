---
name: verify
description: Verificación liviana antes de commitear la landing de Inntuitivo; corre sus chequeos locales y revisa los enlaces internos de las páginas, bajo 3 minutos. Se usa justo antes de cada commit que no sea solo de documentos.
---

# verify (landing): chequeos locales y enlaces, bajo 3 minutos

Ejecuta `bash .claude/skills/verify/verify.sh`: corre los `*-check.sh` locales de la landing (puntos de quiebre, CTA, países, precios, textos, pipefail, demo, nombres) y comprueba que cada enlace interno de las páginas apunte a un archivo que existe y que toda página pública que no es la portada tenga «← Volver a inntuitivo.com» (fuera: `panel/`, que solo redirige) y que «Borrar mis datos» del pie abra en pestaña nueva (`target="_blank"` y `rel` con `noopener`). Imprime comandos, resultado y duración.

## Elementos visibles nuevos (Ricardo, 30-nov-2026)

Todo elemento visible nuevo **reutiliza un patrón que ya existe en el sitio** (clase o componente) y **pasa una revisión visual antes de publicarse**: capturas a 390 y 1280 de cada zona nueva (solo locales, nunca contra producción), revisadas por un subagente sin contexto con esta lista: consistencia con el resto del sitio, jerarquía, palabras o separadores huérfanos, repetición de información y colores de acento usados fuera de su función. El `Verificado:` del commit cita las capturas.

**Prohibido aquí:** la red, `chequeo-en-vivo.sh` (corre al cerrar el cambio, una vez), el deploy y la medición de Umami (`baseline-umami-check.sh`). Tope 3 minutos. Con el resultado se escribe la línea `Verificado: ...` del commit.
