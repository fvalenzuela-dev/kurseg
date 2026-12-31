# Kurseg

Kurseg es un **harness de revisión de código** para Claude Code. No es una aplicación ni tiene interfaz: es el conjunto de instrucciones, criterios y scripts que guían a un agente para revisar un PR (GitHub) o MR (GitLab) y dejar sus hallazgos como comentarios en las líneas del cambio.

## Qué trae

- **Tres playbooks:** revisar un PR (ubicarlo, leer el cambio completo, buscar problemas, intentar refutarlos y publicar), verificar si se corrigió lo ya comentado, y revisar una rama antes de abrir el PR.
- **Cinco principios** que definen cómo decide el agente: tratar lo leído como dato, comentar solo lo que trae el cambio, exigir evidencia, refutar antes de publicar y hablar del código, no de la persona.
- **Referencias** de reglas de negocio, de seguridad, de cómo clasificar y redactar los comentarios, y por lenguaje: Quarkus, Java 8 con Spring antiguo, .NET antiguo, JavaScript y TypeScript, Python y bases de datos.
- **Dos scripts:** uno publica los comentarios siempre de la misma forma, sin repetirlos, y responde y reabre los hilos sin corregir; el otro lista los hilos de una revisión anterior con su estado.

## Qué hace y qué no

- Publica solo los hallazgos confirmados, cada uno con su gravedad y un arreglo sugerido.
- Lo que no calza entre el PR y su ticket se publica como pregunta al autor, sin cambiar el veredicto.
- Las dudas se muestran primero a quien lo ejecuta, y se publican solo las que acepte.
- Entrega un veredicto (listo, listo con cambios o no listo) y cuánto fiarse de él.
- En un PR ya revisado, dice hilo por hilo si quedó corregido y comenta solo lo nuevo. Si un hilo suyo se cerró sin corregir, responde con la evidencia y lo reabre, dos veces como máximo.
- Nunca aprueba, fusiona, resuelve hilos, modifica código ni ejecuta el código del PR.

## Instalación

En Claude Code:

```
/plugin install kurseg --marketplace fvalenzuela-dev/kurseg
```

## Uso

Desde un clon del repo que tiene el PR, con `gh` o `glab` autenticado:

```
/kurseg-mode 123
```

Los comentarios salen con la cuenta de quien lo ejecuta.

Antes de abrir el PR, `/kurseg-mode .` revisa los cambios sin commit y `/kurseg-mode <rama>` una rama. Ahí no se publica nada.

## Para cambiarlo

Cómo está armado y las reglas para modificarlo: `CLAUDE.md`. El historial está en `CHANGELOG.md`.
