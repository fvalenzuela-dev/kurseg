# Gravedad, veredicto y comentarios

## Gravedad

| Gravedad | Significa | Se publica |
| --- | --- | --- |
| `bloqueante` | rompería producción, o corrompe o filtra datos | sí |
| `importante` | defecto o riesgo real que debe corregirse, pero acotado | sí |
| `menor` | mantenibilidad o consistencia; se puede fusionar sin esto | sí |
| `preexistente` | ya existía, es de nivel bloqueante y el cambio lo toca o lo llama; máximo tres | sí |
| `consulta` | el PR y el ticket no calzan, y lo comprobaste; se escribe como pregunta al autor | sí |
| `duda` | no pudiste confirmarlo ni refutarlo; se escribe como pregunta | solo si la persona acepta |

## Veredicto

Se deriva, no se opina:

- algún bloqueante → **no listo**;
- algún importante → **listo con cambios**;
- solo menores, preexistentes, consultas o nada → **listo**.

Las consultas y las dudas no cambian el veredicto, pero se nombran junto a él. El veredicto es información para la persona: no se publica ni reemplaza su decisión.

## Confianza

Dice cuánto fiarse de la revisión según lo que pudo ver. También se deriva: gana la primera fila que calce.

| Confianza | Cuando |
| --- | --- |
| **baja** | no hay ticket, o lo nombra y no pudiste leerlo; tres o más dudas; o un hilo que verificaste sin poder ver qué cambió desde el comentario |
| **media** | la lectura se repartió en subagentes; una o dos dudas; alguna consulta por un criterio sin cubrir o a medias; o hubo algo que no pudiste revisar |
| **alta** | todo lo demás |

Va junto al veredicto y, si no es alta, con todos los motivos de su fila: `Confianza: media (2 dudas, lectura repartida)`. Tampoco se publica.

## Resultado de una corrección

Al verificar un hilo de una revisión anterior, llega a uno de estos resultados y a ningún otro:

| Resultado | Exige | Cuenta para el veredicto |
| --- | --- | --- |
| `corregido en archivo:línea` | señalas el código que lo arregla | no |
| `aclarado` | el hilo es una `duda` o una `consulta` y la respuesta la despeja | no |
| `parcial (<qué falta>)` | arregla una parte y queda un caso | sí, con su gravedad original; se responde en el hilo |
| `resuelto sin corregir` | el hilo está resuelto y el problema sigue en el código | sí, con su gravedad original; se responde y se reabre |
| `pendiente` | el hilo sigue abierto y el problema sigue en el código | sí, con su gravedad original; no se responde |

- `aclarado` no vale para un `bloqueante`, un `importante` ni un `menor`: una respuesta no arregla el código. Si el autor explica por qué no aplica y tiene razón, dilo en la respuesta y deja que la persona decida.
- Que el hilo esté resuelto no prueba nada: se decide leyendo el código.
- Una `duda` o `consulta` sin respuesta y sin cambio en el código queda `pendiente`.

## Qué escribe cada campo

- **`titulo`:** el problema en una frase corta, sin punto final.
- **`cuerpo`:** qué pasa y con qué consecuencia concreta: en qué caso, con qué dato, a quién le afecta. Dos a cuatro frases.
- **`sugerencia`:** una sola acción. Código solo si cabe en pocas líneas.
- **`archivo` y `linea`:** ruta desde la raíz del repo y línea en la versión nueva. Prefiere una línea que el cambio agregó: ahí el comentario queda sobre el diff. Si la línea no está en el diff, el script lo publica como comentario general con su ubicación.
- **`otros`:** las demás ubicaciones del mismo problema, como `ruta:línea`. Un solo hallazgo, no uno por lugar.

No escribas el emoji, el encabezado ni la frase de cierre: los pone el script.

## Consulta o duda

- **`consulta`:** el desajuste con el ticket está comprobado y solo falta saber el motivo. Un criterio sin cubrir o cubierto a medias, un cambio que el ticket no pidió, o una clave de ticket distinta en la rama y en el PR. El `cuerpo` dice qué no calza y dónde buscaste; termina con la pregunta. Un criterio que nada implementa va sin `archivo`.
- **`duda`:** no sabes si el problema existe.

Un defecto es un hallazgo con su gravedad aunque el ticket no lo mencione: `consulta` es solo para lo que no calza con el ticket.

## Formato de `hallazgos.json`

```json
{
  "pr": 123,
  "commit": "<último commit del PR que revisaste, completo>",
  "hallazgos": [
    {
      "gravedad": "bloqueante",
      "titulo": "Consulta dentro del bucle de coberturas",
      "archivo": "src/policy/service.py",
      "linea": 88,
      "cuerpo": "La consulta corre una vez por cobertura. Con 200 coberturas son 200 idas a la base con la transacción abierta.",
      "sugerencia": "Traer todas las coberturas en una sola consulta antes del bucle.",
      "otros": ["src/policy/endorsement.py:42"]
    }
  ],
  "nota": "✅ Revisado sin observaciones"
}
```

`nota` es opcional y va sola, sin hallazgos. `otros` y `sugerencia` son opcionales.

Al verificar correcciones se agrega `respuestas`, una por hilo que sigue sin corregir:

```json
{
  "pr": 123,
  "commit": "<último commit del PR que verificaste, completo>",
  "hallazgos": [],
  "respuestas": [
    {
      "hilo": "<la `marca` del hilo, tal como la entrega hilos.py>",
      "resultado": "resuelto sin corregir",
      "cuerpo": "La consulta sigue dentro del bucle en `src/policy/service.py:90`. El último commit solo cambió el nombre de la variable."
    }
  ]
}
```

- **`resultado`:** `parcial` o `resuelto sin corregir`. Ningún otro se responde.
- **`cuerpo`:** la evidencia de que el problema sigue y qué falta, en dos a cuatro frases. Sin encabezado ni cierre: los pone el script.

## Qué hace `publicar.py`

- **Se detiene** si el PR tiene commits posteriores al revisado.
- **Limpia el texto:** deja inertes las `@menciones` y los comandos que empiezan con `/`.
- **Ubica** cada hallazgo en su línea del diff, o lo deja como comentario general.
- **No repite:** cada comentario lleva una marca oculta, y lo ya publicado se omite. Tope de 30 por corrida.
- **Responde y reabre** los hilos de `respuestas`: deja la respuesta y, si el hilo estaba resuelto, lo reabre. Solo hilos de una revisión hecha con la misma cuenta, una respuesta por commit y dos por hilo como máximo: después decide la persona. Nunca resuelve un hilo.
- **Sin `--aplicar` no publica nada:** solo muestra qué haría.

La marca sale del archivo, la línea y el título: evita repetir la misma tanda, no reconoce un hallazgo cuya línea se movió. Por eso un PR que ya tiene hilos se verifica con `scripts/hilos.py`, que solo lee y los lista con su estado, en vez de revisarse de nuevo.
