# Revisar una rama antes de abrir el PR

Objetivo: que la persona sepa qué corregir antes de pedir revisión. No hay PR, así que no se publica nada: todo queda en la respuesta.

Los pasos citados son de `playbooks/revisar-pr.md`.

1. **Ubica el cambio.** Con `.` son los cambios sin commit; con un nombre, esa rama; sin nada, la rama actual. La base es la rama por defecto del remoto (`git symbolic-ref --short refs/remotes/origin/HEAD`); si no se puede saber, pregúntala una vez. Si la rama es la base y no hay cambios sin commit, dilo y detente.
2. **Arma el diff sin moverte de rama** ni tocar archivos de trabajo:
   - Rama: `git diff origin/<base>...<rama>`, con tres puntos. Los archivos se leen con `git show <rama>:<ruta>`.
   - Sin commit: `git diff HEAD`, más los archivos nuevos que lista `git status --porcelain` con `??`, que se leen del disco.

   Si el diff está vacío, dilo y detente.
3. **Entiende qué intenta lograr** con `git log origin/<base>..<rama>`. Busca el ticket en el nombre de la rama y en los commits, y léelo como dice el paso 3. Si no nombran ninguno, no es un hallazgo todavía: recuérdale a la persona que lo nombre al abrir el PR.
4. **Lee, busca, refuta y clasifica:** pasos 5 a 8, sobre este diff. Las consultas se le hacen a la persona, que aquí es la autora.
5. **No publiques ni escribas `hallazgos.json`.** No corras `scripts/publicar.py`.

**Respuesta:** el veredicto y la confianza; cada hallazgo con su gravedad, `archivo:línea`, la consecuencia y una sugerencia; las consultas; las dudas; y qué no pudiste revisar.
