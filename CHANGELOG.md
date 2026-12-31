# Cambios de Kurseg

La versión vigente está en `harness/.claude-plugin/plugin.json`.

- **Tercer número:** correcciones y ajustes de texto.
- **Segundo número:** algo nuevo, como un playbook, un principio o un script.
- **Primer número:** cambia la forma de usarlo o los límites de autonomía.

## 2.0.0 (2026-12-31)

- **Cambia la autonomía:** al verificar correcciones, Kurseg responde en los hilos que siguen sin corregir y reabre los que estaban resueltos. Antes solo se lo informaba a la persona. Lo hace `scripts/publicar.py` con el campo nuevo `respuestas` de `hallazgos.json`, y solo para los resultados `parcial` y `resuelto sin corregir`.
- Límites que pone el script: solo hilos de una revisión hecha con la misma cuenta, una respuesta por commit y dos por hilo como máximo; después decide la persona. Un hilo que sigue abierto no se responde. Nunca resuelve un hilo.
- `scripts/hilos.py` entrega además el identificador de cada hilo y los commits en que ya se le respondió.

## 1.1.0 (2026-12-31)

- Playbook nuevo, `verificar-correcciones`: en un PR o MR que ya tiene hilos de una revisión anterior, da un resultado a cada hilo (corregido, aclarado, parcial, resuelto sin corregir o pendiente) leyendo el código actual, y publica solo lo nuevo que traen los últimos commits. `revisar-pr` cambia a este playbook cuando encuentra hilos, para no repetir comentarios.
- Script nuevo, `scripts/hilos.py`: lista los hilos publicados con su gravedad, su lugar, el commit comentado, si están resueltos y sus respuestas. Solo lee.
- Playbook nuevo, `revisar-rama`: revisa una rama o los cambios sin commit antes de abrir el PR. No publica nada. `/kurseg-mode` a secas, sin PR abierto, ahora revisa la rama actual en vez de detenerse.
- Confianza: junto al veredicto va cuánto fiarse de la revisión (alta, media o baja), derivada por tabla y con sus motivos.
- Autonomía: responder en un hilo queda nombrado entre lo que nunca se hace. Lo que sigue sin corregir se le informa a la persona.

## 1.0.0 (2026-12-31)

- **Cambia la autonomía:** gravedad nueva, `consulta` (💬 Para consultar), para lo que no calza entre el PR y su ticket: criterio sin cubrir o a medias, cambio fuera de alcance, o clave de ticket distinta en la rama y en el PR. Antes iba como `duda` y se publicaba solo si la persona aceptaba; ahora se publica directo, como pregunta al autor, y no cambia el veredicto.
- El ticket se busca según la plataforma: en un PR de GitHub es un issue del repo; en un MR de GitLab, una tarjeta de Jira.
- Un PR o MR que no nombra ningún ticket recibe un comentario `menor` que lo avisa: no bloquea ni cambia el veredicto.
- Seguridad: cinco casos que faltaban. Expresión regular armada con datos de fuera, JSON con tipos que elige el propio dato, comparación de tokens en tiempo constante, rechazos de acceso sin registro, y `Dockerfile` como root o con imagen `latest`.

## 0.2.0 (2026-12-31)

- Seis referencias por lenguaje: Quarkus, Java 8 con Spring antiguo, .NET antiguo, JavaScript y TypeScript, Python, y datos (SQL Server, PostgreSQL y MongoDB). Se lee solo la que calza con los archivos del cambio.
- Referencia de reglas de negocio, que se lee siempre: criterios de aceptación del ticket, casos límite, seguros y finanzas, datos sensibles, idioma del código, secretos y configuración sensible.
- El playbook las usa al buscar problemas y al delegar la lectura en subagentes, y lee el ticket cuando el PR lo nombra.

## 0.1.1 (2026-12-31)

- README: explica que Kurseg es un harness de revisión de código, qué trae, qué hace y qué no, y cómo se instala.

## 0.1.0 (2026-12-31)

- Base: `/kurseg-mode <PR>` revisa un PR o MR y publica los hallazgos confirmados en sus líneas. Las dudas se muestran antes a la persona.
- Cinco principios, referencias de seguridad y de comentarios, y `scripts/publicar.py`.
- Nunca aprueba, fusiona ni resuelve hilos.
