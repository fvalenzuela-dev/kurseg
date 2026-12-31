# Cambios de Kurseg

La versión vigente está en `harness/.claude-plugin/plugin.json`.

- **Tercer número:** correcciones y ajustes de texto.
- **Segundo número:** algo nuevo, como un playbook, un principio o un script.
- **Primer número:** cambia la forma de usarlo o los límites de autonomía.

## 0.2.0 (2026-12-31)

- Seis referencias por lenguaje: Quarkus, Java 8 con Spring antiguo, .NET antiguo, JavaScript y TypeScript, Python, y datos (SQL Server, PostgreSQL y MongoDB). Se lee solo la que calza con los archivos del cambio.
- Referencia de reglas de negocio, que se lee siempre: criterios de aceptación del ticket, casos límite, seguros y finanzas, datos sensibles, idioma del código, secretos y configuración sensible.
- El playbook las usa al buscar problemas y al delegar la lectura en subagentes, y lee el ticket cuando el PR lo nombra.
- El repo pasa a ser privado, porque ahora trae reglas de una empresa.

## 0.1.1 (2026-12-31)

- README: explica que Kurseg es un harness de revisión de código, qué trae, qué hace y qué no, y cómo se instala.

## 0.1.0 (2026-12-31)

- Base: `/kurseg-mode <PR>` revisa un PR o MR y publica los hallazgos confirmados en sus líneas. Las dudas se muestran antes a la persona.
- Cinco principios, referencias de seguridad y de comentarios, y `scripts/publicar.py`.
- Nunca aprueba, fusiona ni resuelve hilos.
