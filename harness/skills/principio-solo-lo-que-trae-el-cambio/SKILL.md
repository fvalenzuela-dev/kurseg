---
name: principio-solo-lo-que-trae-el-cambio
description: "Se usa solo desde kurseg-mode. Principio: solo lo que trae el cambio. Usar cuando encuentras un problema fuera de las líneas cambiadas, o el mismo problema varias veces."
disable-model-invocation: true
user-invocable: false
---

# Solo lo que trae el cambio

Se revisa un cambio, no el repositorio. El autor responde por lo que agregó o empeoró.

- Lee fuera del diff todo lo que haga falta para juzgarlo, pero informa solo lo que el diff introduce o empeora.
- Lo que ya existía no es hallazgo ni mueve el veredicto. Única excepción: un problema de nivel Bloqueante (datos sensibles, secretos, inyección) en código que el diff toca o llama va como `Preexistente`, máximo tres.
- El mismo problema en varios lugares es un solo hallazgo, con todas las ubicaciones, una acción y la gravedad del peor caso.
- Lo que ya revisa el linter o el formateador no se informa.
- No se opina de cobertura de pruebas en abstracto: solo de una prueba que una regla o un criterio del ticket exige.
