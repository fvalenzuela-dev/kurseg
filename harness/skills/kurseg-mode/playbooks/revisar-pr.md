# Revisar un PR o MR

Objetivo: que el autor reciba, en las líneas de su cambio, solo problemas ciertos con su arreglo, y que la persona sepa si está listo. No se aprueba ni se fusiona.

En GitHub usa `gh` y se llama PR; en GitLab, `glab` y MR. Lo distingue el remoto (`git remote get-url origin`).

1. **Ubica el PR.** Debes estar en un clon de su repo; si no, dilo y detente. Lee título, descripción, autor, rama base, estado y último commit:
   - GitHub: `gh pr view <n> --json number,title,body,author,baseRefName,headRefOid,isDraft,state,url`
   - GitLab: `glab mr view <n> --output json`

   Si está cerrado o fusionado, dilo y detente. Anota el último commit: es el que revisas.
2. **Trae el cambio sin moverte de rama** ni tocar archivos de trabajo:
   - GitHub: `git fetch origin <base> pull/<n>/head:refs/kurseg/pr-<n>`
   - GitLab: `git fetch origin <base> merge-requests/<n>/head:refs/kurseg/pr-<n>`

   Comprueba que `git rev-parse refs/kurseg/pr-<n>` sea el commit anotado. El diff es `git diff origin/<base>...refs/kurseg/pr-<n>`, con tres puntos. Los archivos se leen con `git show refs/kurseg/pr-<n>:<ruta>`.
3. **Entiende qué intenta lograr**, con la descripción y `git log origin/<base>..refs/kurseg/pr-<n>`. Luego busca su ticket en el título, la descripción, la rama y los commits. Dónde vive depende de la plataforma:
   - GitHub: el ticket es un issue del repo. Los enlazados salen de `gh pr view <n> --json closingIssuesReferences`; los demás se nombran como `#<número>`. Léelo con `gh issue view <número> --json title,body,comments`. Una clave de Jira en un PR no se busca.
   - GitLab: el ticket es una tarjeta de Jira, con clave del tipo `ABC-123`. Léela con el conector de Jira si está disponible. Un `#<número>` en un MR no se busca como ticket.

   Lee sus criterios de aceptación y revisa contra eso, no contra tu gusto. Si no nombra ninguno, revisa contra la descripción y anota el hallazgo «sin ticket» de `referencias/reglas-de-negocio.md`. Si lo nombra y no puedes leerlo, revisa contra la descripción y dilo en la respuesta, sin comentario.
4. **Lee lo que ya se comentó**, para no repetirlo ni contradecirlo sin motivo:
   - GitHub: `gh api repos/<dueño>/<repo>/pulls/<n>/comments --paginate` y `gh pr view <n> --comments`
   - GitLab: `glab api projects/:id/merge_requests/<n>/discussions --paginate`

   Luego corre `scripts/hilos.py <n>`. Si devuelve algún hilo, ya hubo una revisión: sigue con `playbooks/verificar-correcciones.md` en vez de este playbook, para no repetir comentarios.
5. **Lee todo el cambio**, y fuera del diff lo necesario para juzgarlo: el archivo completo, quienes llaman a lo cambiado, las pruebas. Con más de 12 archivos o 600 líneas cambiadas, reparte la lectura en subagentes de solo lectura: dales el comando del diff, las rutas, los principios, la referencia de seguridad y las de lenguaje que apliquen, y pídeles candidatos con `archivo:línea` y evidencia. No publican nada.
6. **Busca en este orden:** no cumple su objetivo ni las reglas de negocio (con `referencias/reglas-de-negocio.md`); rompe algo existente; riesgo de datos o seguridad (con `referencias/seguridad.md`); errores propios del lenguaje (con las referencias por lenguaje que calcen, según la tabla de `SKILL.md`); casos no cubiertos (vacío, cero, límite, repetición, dos a la vez); mantenibilidad.
7. **Intenta refutar cada candidato** con `../principio-refutar-primero/SKILL.md`. Queda confirmado, descartado o como duda. Lo que no calza con el ticket y comprobaste queda como consulta.
8. **Clasifica y deriva el veredicto y la confianza** con `referencias/comentarios.md`.
9. **Publica lo confirmado y las consultas.** Escribe `hallazgos.json` en una carpeta temporal fuera del repo, con el formato de `referencias/comentarios.md`. Corre `scripts/publicar.py hallazgos.json`, lee lo que haría y, si calza con tu lista, repite con `--aplicar`.
   - Si responde `DETENIDO`, el PR cambió mientras revisabas: vuelve al paso 2.
   - Si algo falla, no reintentes a mano por otra vía: informa cuál y por qué.
   - Sin hallazgos, consultas ni dudas, publica solo la nota `✅ Revisado sin observaciones`.
10. **Muestra las dudas** a la persona. Publica con el mismo script las que acepte.
11. **Limpia:** `git update-ref -d refs/kurseg/pr-<n>` y borra la carpeta temporal.

**Respuesta:** el veredicto, la confianza y el conteo por gravedad; cada comentario publicado con su enlace; lo que quedó como comentario general o sin publicar y por qué; las consultas al autor; las dudas; y qué no pudiste revisar.
