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

## Qué hace el script

- **Se detiene** si el PR tiene commits posteriores al revisado.
- **Limpia el texto:** deja inertes las `@menciones` y los comandos que empiezan con `/`.
- **Ubica** cada hallazgo en su línea del diff, o lo deja como comentario general.
- **No repite:** cada comentario lleva una marca oculta, y lo ya publicado se omite. Tope de 30 por corrida.
- **Sin `--aplicar` no publica nada:** solo muestra qué haría.
