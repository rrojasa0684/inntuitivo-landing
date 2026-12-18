# Reglas del repo `inntuitivo-landing` (www.inntuitivo.com, GitHub Pages)

## Ponytail (#132) y Caveman (#133, no instalado): LAS REGLAS DEL PROCESO MANDAN SOBRE PONYTAIL Y CAVEMAN

Ponytail (plugin de Claude Code, MIT) recorta código innecesario. Está instalado en los dos repos en modo «full»; nunca se sube a «ultra». **Las reglas del proceso mandan sobre Ponytail:** un test por criterio, la red de seguridad, los avisos, las validaciones, el manejo de errores, la accesibilidad y la seguridad SIEMPRE se escriben; Ponytail recorta código innecesario, nunca esto. Si una instrucción de Ponytail choca con una regla de este archivo, gana este archivo. Medición automática en el cierre semanal: líneas y tokens escritos por corrida contra las anteriores; si recortó un test, aviso, validación o red de seguridad, pasa solo a «light» y se registra en `docs/ABIERTO-ENTRE-SESIONES.md` y `docs/memoria/herramientas-evaluadas.md`, sin preguntar.

**context-mode tampoco está instalado** (hereda las credenciales de ssh y gh; sin forma de quitarlo, #131). Solo Ponytail está instalado.

**Caveman (#133, 1-nov-2026): NO instalado** (crítico en SkillSpector; detalle en el repo del motor, `docs/memoria/herramientas-evaluadas.md`). Si alguna vez se instala, los textos que ve un cliente (correos, pantallas, landing) se escriben completos y cuidados, nunca en voz corta; los reportes a Ricardo pueden ser cortos, pero siempre en español y con todo lo que pide el prompt, y las advertencias y decisiones en frases completas.

## Alcance cerrado antes de empezar y suite sin nada pesado en paralelo (16-nov-2026)

1. Todo el alcance de una corrida se define antes de empezar. Lo que surja a mitad va a la siguiente corrida, salvo que sea urgente (producción caída, datos o cobros en riesgo).
2. Mientras corre la suite completa no se corre nada pesado en paralelo: ni tests dirigidos, ni Playwright, ni subagentes que ejecuten código. Solo esperar o editar documentos.

Motivo: el 16-nov se sumó alcance a mitad de corrida, cada cambio de `app/` invalidó la suite y se repitió; con la Mac cargada una suite pasó de 4 a 10 minutos a 34 a 44.

## Ciclo de desarrollo (adoptado el 27-oct-2026, decisiones #44 y #45 de Ricardo; versión liviana del 31-oct-2026, decisiones #121 a #123)

El documento completo es el del motor (`../outreach-engine/docs/PROCESO-DESARROLLO.md`; `docs/PROCESO-DESARROLLO.md` de acá solo apunta a él); las reglas de corrida, la skill `corrida-inntuitivo` del motor. Si algo de este archivo choca con ellos, mandan ellos.

- Al empezar cada sesión se lee SOLO `docs/PROCESO-DESARROLLO.md` de la landing (arranque liviano, #131; el motor lee además su ABIERTO y el estado de su contexto, y la sesión de la landing los lee solo para el cierre semanal; el resto se lee cuando la tarea lo toca) y se confirma que `git config core.hooksPath` vale `.githooks` (el hook es por clon; `bash githook-pre-commit-check.sh --clon` lo verifica).
- Antes de tocar nada se clasifica el trabajo (funcionalidad, defecto, code review, auditoría, documentación), su **tamaño** (chico: 20 a 40 minutos; mediano: 60 a 90; lo grande se parte en piezas medianas, cada una con su publicación) y su **riesgo** (alto, medio, bajo; ante la duda, se sube un nivel de riesgo, no de tamaño). Una funcionalidad por corrida; el alcance no crece a mitad de corrida; todas las decisiones de producto se piden juntas antes de construir.
- Una funcionalidad nueva lleva spec en `docs/specs/` (plantilla `docs/specs/PLANTILLA-SPEC.md`, archivo `AAAA-MM-DD-<tema>.md`) y espera la aprobación de Ricardo.
- **Cualquier cambio visual pasa por la etapa 1 (Design System) con un mock aprobado por Ricardo antes de tocar el sitio.**
- **Esperas con tope (1-dic-2026):** ninguna espera se escribe a mano; todas van con `bash ../outreach-engine/ops/esperar.sh`.
- Ramas `feat/<tema>` o `fix/<tema>` desde `main` actualizado. Nunca cambios del sitio directo sobre `main`: el hook `.githooks/pre-commit` rechaza en `main` todo commit que no sea solo documentación (lo que está bajo `docs/` o termina en `.md`). Los merges no se bloquean. **Nunca se usa `--no-verify`** (ya no hay escape en el `pre-push`: el comentario `baseline` de `index.html` lo escribe solo el hook de pre-commit con los números de Umami que deja `ops/desplegar.sh` del motor en `out/umami-baseline.json`; con el archivo ausente o de más de 24 h el commit y el push se frenan y se corre `ops/desplegar.sh`; el agente no fabrica la marca; prueba: `bash baseline-umami-check.sh`).
- El merge a `main` se hace en local y se empuja `main`, para que el `pre-push` compare contra el `main` remoto real (un merge hecho en GitHub no pasa por ningún hook local).
- **Se publica con merge a `main`: GitHub Pages publica solo.** Un merge es un despliegue; tras él se confirma que `www.inntuitivo.com` responde 200 y que lo bloqueado de abajo no cambió.
- **Una sola ronda de revisión adversarial**, de Opus y solo si el cambio toca deploy, pagos, los permisos o los hooks de git, borrado de datos o parches de Postgres (26-nov; `.claude/agents/revisor-adversarial.md`, solo lectura). No tiene Bash: quien lo lanza le pega `git diff <rango>` y `git diff --stat <rango>` en el prompt (sin diff no revisa). Segunda ronda solo si se corrigió un defecto de severidad alta, y solo sobre ese diff. En la corrida se arregla todo DEFECTO, toda observación de impacto medio o alto y toda menor que se resuelva en menos de 15 minutos; las menores más largas van al lote semanal del motor (`docs/LOTE-SEMANAL.md` del repo del motor, #121), con una semana como máximo. Una observación que exige una decisión de producto va a decisión de Ricardo con recomendación.
- **Cierre semanal automático (#127, 31-oct-2026):** Ricardo nunca lo inicia. Al empezar cualquier sesión, antes de su pedido, Claude Code mira la fecha del último cierre semanal en `docs/ABIERTO-ENTRE-SESIONES.md` del motor y si hubo commits en el motor o en esta landing desde entonces; si pasaron 7 días o más y hubo cambios, hace primero el cierre semanal completo (#123, ver `docs/PROCESO-DESARROLLO.md`) sin preguntar y luego sigue con el pedido; sin cambios, no hace nada y lo anota en una línea.
- **Vulnerabilidades de dependencias (#130, 1-nov-2026):** las arregla Claude Code solo. Al empezar una sesión, antes del pedido de Ricardo, se mira en el motor si `pip-audit` reportó vulnerabilidades nuevas (`requirements.lock`); si las hay, se actualizan las librerías afectadas a la versión mínima que las arregla, se corre la suite del motor y se despliega, sin preguntar (ver `CLAUDE.md` del motor). El servidor nunca se actualiza solo sin la suite. El aviso por correo dice «Se arreglan solas al abrir Claude Code la próxima vez; no tienes que hacer nada».
- **Recorrido focal y cierre liviano (#122, #123):** tras publicar un cambio de riesgo medio o alto se recorre solo lo tocado en Chromium, en celular y en computadora (`ops/rtr-focal.sh` del motor); el Ready to Release completo corre en el cierre semanal. El cierre de cada corrida es liviano (ABIERTO del motor, limpieza y `ops/cierre-sin-pendiente.sh`); Graphify, bóveda, contexto y code review de la etapa solo en el cierre semanal o de etapa (26-nov). Ninguna decisión sin resolver se saca de ESPERANDO para que dé cero. Cerrar o abrir una decisión es solo documentación (sección ESPERANDO de ABIERTO del motor): no requiere deploy.
- **Recorrido focal en local con las reglas reales (#179, 5-nov-2026):** el recorrido focal corre en local con la misma CSP y los mismos límites de nginx que producción antes del deploy (`bash ops/recorrido/replica.sh arriba` (del motor), luego `correr <carpeta> <flujos>`, luego `abajo`); un defecto que solo aparece en producción es un hueco del recorrido local y se cierra ahí.
- **Reglas del 2-nov-2026 (#140), las mismas del motor:** si un arreglo depende de datos de producción, diagnóstico y arreglo van en el mismo deploy; por sesión, una suite paralela y un deploy (solo un deploy fallido justifica un segundo; documentación sola no corre la suite); un script temporal no se despliega con fecha de vencimiento: se borra en la misma corrida o va al lote semanal con fecha.
- **Antes de la única suite completa (3-nov-2026):** correr solo los tests de lo tocado y de lo que depende de ello. Si la suite completa falla por el cambio, se arregla, se corren solo los tests que fallaron y la suite completa se repite una sola vez.
- **Commit antes de la suite (4-nov-2026):** antes de la única suite completa, todo queda commiteado en la rama: una suite sobre un árbol sin commitear no escribe la marca y obliga a repetirla.
- **Prueba del buscador (#155, 4-nov-2026):** la prueba de las 35 empresas se remide sola cuando cambia el código que decide qué es un decisor válido (su «versión» es la huella de la lista `ELEMENTOS_QUE_DECIDEN` de `app/prospecting/buscador_decisores.py`) y cada 30 días; nunca se publica una cifra sin «verificacion vigente: si» en la línea «PRUEBA DECISORES» del deploy.
- **PROGRAMADO es solo para causas externas.** El trabajo propio con fecha se presenta a Ricardo con la opción de cerrarlo hoy (3-nov-2026, #142).
- **Ninguna decisión sin resolver se saca de ESPERANDO para que dé cero:** una decisión de producto sin resolver figura siempre en ESPERANDO DECISIÓN DE RICARDO, con opciones y una recomendada.
- **Un cambio en la landing no está terminado hasta que el chequeo en vivo de lo publicado pasa** (2-nov-2026): `chequeo-en-vivo.sh` mira www.inntuitivo.com, no el repo, y lo corre `.github/workflows/chequeo-en-vivo.yml` después de cada publicación de Pages y todos los días; se confirma en verde antes de dar un cambio por cerrado.
- **Revisiones ECC y Opus del hook (18-dic-2026):** cuando el hook de pre-commit pida las revisiones ECC y Opus, se lanzan subagentes con las instrucciones de `../outreach-engine/.claude/agents/` (`code-reviewer`, `security-reviewer`, `revisor-adversarial`) sobre el diff staged, sin preguntar; solo se escriben en el commit las que de verdad se hicieron.
- Los `*-check.sh` de la raíz y sus workflows siguen siendo los candados de CI; el hook se prueba con `githook-pre-commit-check.sh`.
- **Docker (4-nov-2026):** `docker builder prune` nunca a mano. En la Mac la poda es solo `ops/mac-poda-docker.sh` del motor (solo los volúmenes huérfanos de la suite, nunca uno con nombre propio ni en uso); en el droplet, la limpieza del deploy (#134).
- «You should know» (plugin de Claude Code) se evaluó del 27-oct al 3-nov y Claude Code lo **retiró el 3-nov con datos (#141)**: sin línea base del uso del plan que muestre ahorro, se apaga (`docs/memoria/herramientas-evaluadas.md` del motor). Ningún agente ejecuta comandos de plugins.

## Copy bloqueado (decisión de Ricardo, 3-oct-2026): no se toca, ni en texto ni en estructura

1. **El hero completo, con su panel visual.**
2. **La sección de partners** (título, subtítulo y carrusel de logos).
3. **El banner «🪐 Tu plataforma de agentes de IA más innovadora e inntuitiva ✨»** y su línea de apoyo.

Ningún agente cambia ni reordena estos bloques. Los textos exactos están en `docs/memoria/copy-landing-bloqueado-3oct.md` del repo del motor (`outreach-engine`). El cumplimiento legal se resuelve con texto legal y cambios fuera de estos bloques.

## CI de main (decisión #48, 28-oct-2026)

En cada push a main, `.github/workflows/githook-check.yml` corre `ci-solo-docs-en-main.sh`: marca en rojo un commit de código que llegó sin pasar por una rama (misma lista blanca del hook: docs/ y archivos .md). Avisa, no bloquea.

Los merges a `main` se hacen siempre con `--no-ff`: un avance rápido, squash o rebase deja commits de código directos en la línea principal y la CI los marca en rojo.

- **Clave SSH (4-nov-2026):** al empezar cada sesión, si `ssh-add -l` no tiene identidades, se corre `ssh-add --apple-load-keychain -q`, que la carga desde el Llavero sin pedir nada (`~/.ssh/config` ya trae `AddKeysToAgent` y `UseKeychain` para github.com y el droplet). Nunca se le pide a Ricardo una frase de paso dentro de Claude Code.
