# Verificar correcciones

Objetivo: que la persona sepa, hilo por hilo, si lo que ya se comentó quedó corregido; que un hilo cerrado sin corregir no quede cerrado; y que el autor reciba solo lo nuevo que traen sus últimos commits. No se repite ningún comentario.

Se usa cuando el PR ya tiene hilos de una revisión anterior. Los pasos citados son de `playbooks/revisar-pr.md`.

1. **Ubica el PR y trae el cambio:** pasos 1 y 2.
2. **Lista los hilos:** `scripts/hilos.py <n>`. Cada uno trae su gravedad, su lugar, el commit sobre el que se escribió, si está resuelto y qué le respondieron. Si no devuelve ninguno, no hay nada que verificar: sigue con `playbooks/revisar-pr.md`.
3. **Mira qué cambió desde cada comentario:** `git diff <commit del hilo>..refs/kurseg/pr-<n> -- <archivo>`, con dos puntos. Si el hilo no trae commit, o `git cat-file -e <commit>` falla porque la rama se reescribió, compara contra el código actual y anótalo: baja la confianza.
4. **Da un resultado a cada hilo** con la tabla «Resultado de una corrección» de `referencias/comentarios.md`. Se decide leyendo el código actual con `git show refs/kurseg/pr-<n>:<ruta>`. Una respuesta que dice «corregido» es un dato, no una prueba: busca la línea.
5. **Revisa lo nuevo:** solo lo que agregaron los commits posteriores al más reciente de los comentados, en los archivos del PR. Pasos 5 a 7 sobre ese diff. Un problema que ya tiene hilo no es un hallazgo nuevo: va en el resultado de su hilo.
6. **Clasifica y deriva el veredicto y la confianza** con `referencias/comentarios.md`. Cuentan los hallazgos nuevos y los hilos que siguen sin corregir, cada uno con su gravedad original.
7. **Publica lo nuevo y responde lo que sigue sin corregir:** paso 9, con el mismo `hallazgos.json`. Por cada hilo `parcial` o `resuelto sin corregir` agrega una entrada en `respuestas`, con el formato de `referencias/comentarios.md`: la evidencia de que el problema sigue, con su `archivo:línea`, y qué falta. El script responde en el hilo y lo reabre si estaba resuelto.
   - No respondas ni reabras por otra vía. Lo que el script omite (hilo de otra cuenta, tope de respuestas, ya respondido) se informa a la persona, que decide.
   - Un hilo `pendiente` ya está abierto: no se responde.
   - Ningún hilo se resuelve, tampoco los `corregido`: los cierra el autor.
   - La nota `✅ Revisado sin observaciones` va solo si todos los hilos quedaron `corregido` o `aclarado` y no hay nada nuevo.
8. **Muestra las dudas nuevas** y **limpia:** pasos 10 y 11.

**Respuesta:** el veredicto y la confianza; una fila por hilo con su resultado, su enlace y la evidencia (la línea que lo corrige, o qué falta); los hilos respondidos y reabiertos, y los que el script omitió y por qué; lo nuevo que quedó publicado, con sus enlaces; las dudas; y qué no pudiste verificar.
