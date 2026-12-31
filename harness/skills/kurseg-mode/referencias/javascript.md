# JavaScript y TypeScript

Leer cuando el cambio toca `package.json`, `*.js`, `*.ts`, `*.jsx` o `*.tsx`. Deja fuera lo que ESLint o Prettier ya exigen: informa solo lo que un linter no ve. Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

## Async

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Función `async` llamada sin `await` y sin `.catch` | Rechazo sin manejar. Desde Node 15 bota el proceso | `await`, o `.catch` explícito |
| `await` dentro de un `for` sobre elementos independientes | Ejecución en serie: la demora se multiplica por la cantidad | `Promise.all(items.map(...))` |
| `Promise.all` donde una falla no debe cancelar el resto | Un rechazo descarta todos los resultados | `Promise.allSettled` |
| `forEach` con una función asíncrona | `forEach` ignora la promesa: el código sigue antes de que termine el trabajo | `for...of` con `await`, o `Promise.all(map(...))` |
| `new Promise` envolviendo algo que ya devuelve una promesa | Pierde errores | Usar la promesa directo |
| `fetch`/`axios` sin tiempo máximo | Un servicio colgado deja la petición esperando para siempre | `AbortController` con tiempo máximo, o la opción del cliente |

## Errores

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `try/catch` que registra y sigue | El código siguiente corre con datos inválidos | Retornar, o relanzar |
| `catch (e) { throw new Error(e.message) }` | Pierde la traza y la causa | `new Error(msg, { cause: e })` |
| Manejador asíncrono de Express sin envoltorio ni try/catch | Express 4 no captura errores asíncronos: la petición queda colgada | Envolver el manejador, o usar Express 5 |
| Respuesta de error con la traza o el mensaje interno | Expone detalle interno | Mensaje genérico hacia fuera, detalle al registro |
| Rechazo manejado recién dos niveles más arriba | Se pierde con facilidad al refactorizar | Manejarlo donde todavía hay contexto |

## Corrección

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `==` cuando los operandos pueden ser `0`, `""`, `null` o `undefined` | Conversiones inesperadas (`0 == ""` es verdadero) | `===` |
| `if (value)` sobre un número o un texto que puede valer `0` o `""` | Descarta valores válidos. Común en montos | `value !== undefined`, o `value != null` |
| `parseInt` sin base | Lectura en octal de textos que empiezan con cero | `parseInt(s, 10)` o `Number(s)` |
| Mutar un parámetro, o un arreglo u objeto que viene de fuera | Quien llamó ve el cambio; en React rompe la memoización y el render | Copiar antes: spread o `structuredClone` |
| `sort()` sobre números sin comparador | Ordena como texto: `[10, 9, 1]` queda `[1, 10, 9]` | `sort((a, b) => a - b)` |
| Aritmética de punto flotante con dinero | `0.1 + 0.2 !== 0.3`. Ver `reglas-de-negocio.md` | Centavos enteros, o una biblioteca decimal |
| Sumar días a un `Date` en milisegundos | Falla con el cambio de hora | Una biblioteca de fechas, u operaciones a nivel de fecha |
| `?.` ocultando un valor que debe existir | Un error visible pasa a ser un `undefined` silencioso que sigue adelante | Validar y fallar de forma explícita |

## Seguridad

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Consulta SQL o de Mongo armada con plantillas de texto y datos del usuario | Inyección. **bloqueante** | Consulta parametrizada, o los marcadores del driver |
| `innerHTML`, `dangerouslySetInnerHTML` o `v-html` con un valor que no es constante | XSS. **bloqueante** | Nodos de texto, o sanear con DOMPurify |
| `eval`, `new Function`, `setTimeout` con un texto | Ejecución arbitraria | Quitarlo |
| Clave, token o cadena de conexión en código del frontend o en un `.env` versionado | Llega al navegador o al repo. **bloqueante** | Solo en el servidor; rotar el valor filtrado |
| Endpoint nuevo sin comprobación de acceso | Endpoint abierto | Middleware explícito |
| Cuerpo de la petición usado sin validar | Confusión de tipos e inyección más adelante | Validación con esquema (zod, joi, class-validator) |
| CORS en `*` en un endpoint con autenticación | Cualquier origen puede llamarlo con credenciales | Lista explícita de orígenes |

## TypeScript

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `any` agregado en el diff | Apaga la comprobación para todo lo que viene después | `unknown` con una comprobación que lo acote, o el tipo real |
| `as` sobre datos que vienen de una API | El compilador cree en una forma que nadie verificó | Validación en el borde, al ejecutar |
| `!` para afirmar que no es nulo | Silencia justo la comprobación que atraparía el error | Acotar el tipo como corresponde |
| `@ts-ignore` / `@ts-expect-error` | Esconde un error real | Arreglarlo, o justificarlo en un comentario |

## Node y Express

- Dependencia nueva en `package.json`: revisar que el nombre no sea una imitación y que la versión esté fija o acotada a propósito.
- `process.env.X` leído sin valor por defecto ni validación al arrancar: falla al atender una petición, en producción, en el ambiente donde falta.
- Trabajo bloqueante (`readFileSync`, un bucle pesado, `JSON.parse` de algo grande) en un manejador de peticiones: detiene el event loop para todos los usuarios.
- Tamaño del cuerpo o de un archivo subido sin límite: se agota la memoria.

## React

Solo si el diff toca componentes.

- Dependencia faltante en el arreglo de un `useEffect`: el efecto usa valores viejos.
- Efecto que se suscribe o crea un temporizador sin limpieza: fuga y `setState` después de desmontar.
- Índice del arreglo como `key` en una lista que se reordena o se filtra: el estado queda en el elemento equivocado.
- Estado actualizado desde el valor anterior sin la forma funcional (`setX(x + 1)`): se pierden actualizaciones cuando se agrupan.
