# Kurseg

Harness para revisar un PR o MR con un agente y dejar los comentarios en el proyecto. Sin interfaz. Todo se escribe en español.

## Estructura

- `harness/skills/kurseg-mode/`: skill principal, con sus `playbooks/`, `referencias/` y `scripts/`.
- `harness/skills/principio-*/`: un principio por skill. Se usan solo desde `/kurseg-mode`.
- `.claude-plugin/marketplace.json` y `harness/.claude-plugin/plugin.json`: hacen de `harness/` un plugin instalable. La versión va solo en `plugin.json`.
- `.claude/skills`: enlace a `harness/skills`, para probar aquí antes de publicar. Edita siempre en `harness/`.

## Al cambiar algo

- Parte de un caso real: una revisión que salió mal o un comentario que sobró. Sin caso, no agregues nada.
- Pasos → playbook. Criterio → principio. Algo que debe ocurrir siempre igual → script, no texto.
- Todo playbook, principio o referencia nuevo va en las tablas de `kurseg-mode/SKILL.md`. Un archivo que no está en la tabla no se usa.
- Si tocas un script: `python3 -m unittest discover -s harness/skills/kurseg-mode/scripts`. Deben funcionar con Python 3.9 y sin dependencias.
- Sube la versión en `plugin.json` y anota el cambio en `CHANGELOG.md`, una vez por PR.
- Este repo es privado: `referencias/reglas-de-negocio.md` trae reglas y nombres de una empresa. No lo hagas público sin sacarlos antes.
