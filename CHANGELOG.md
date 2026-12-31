# Cambios de Kurseg

La versión vigente está en `harness/.claude-plugin/plugin.json`.

- **Tercer número:** correcciones y ajustes de texto.
- **Segundo número:** algo nuevo, como un playbook, un principio o un script.
- **Primer número:** cambia la forma de usarlo o los límites de autonomía.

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
