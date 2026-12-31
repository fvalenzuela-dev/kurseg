# Datos: SQL Server, PostgreSQL y MongoDB

Leer cuando el cambio toca `*.sql`, migraciones (Flyway, Liquibase, EF, Alembic) o código de acceso a datos (DAO, repositorio, Panache, EF, driver de Mongo). Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

## Cualquier motor

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Consulta dentro de un bucle | 200 elementos son 200 idas a la base, cada una con su demora de red | Una consulta con `IN (...)` y agrupar en memoria |
| Columna nueva en un `WHERE` o `JOIN` sin índice | Recorre la tabla entera. Pasa con los datos de desarrollo y es fatal con el volumen de producción | Comprobar que el índice existe; si no, agregarlo en el mismo PR |
| `SELECT *` | Se rompe al agregar una columna, mueve datos que nadie usa e impide los índices que cubren la consulta | Nombrar las columnas |
| Paginación sin un `ORDER BY` determinista | Las filas se repiten o desaparecen entre páginas | `ORDER BY` por una clave única, o con desempate |
| `OFFSET` en una tabla grande | El motor igual recorre las filas saltadas: la página 500 es lenta | Paginación por clave (`WHERE id > último`) |
| Transacción que abarca una llamada HTTP remota | Retiene la conexión mientras dura la llamada: se agota el pool | Hacer la llamada fuera |
| Bloqueo explícito o `SELECT FOR UPDATE` sin un orden acordado | Bloqueo mutuo entre dos caminos que bloquean en distinto orden | Bloquear siempre en el mismo orden |
| Dos escrituras que deben ocurrir juntas, sin transacción | Estado a medias si falla una | Envolverlas |
| Leer, modificar y escribir sin versión ni bloqueo | Se pierde una actualización cuando hay dos a la vez | Bloqueo optimista (columna `version`), o actualización condicional |
| `DELETE`/`UPDATE` sin `WHERE`, o con uno que puede calzar con todo | Pérdida masiva de datos. **bloqueante** | Comprobar el predicado; exigir una condición acotada |
| Función aplicada a una columna con índice en el `WHERE` (`YEAR(created_at) = 2024`, `UPPER(email)`) | El índice no se puede usar | Predicado por rango (`created_at >= ... AND created_at < ...`), o un índice funcional |
| `OR` entre columnas distintas | Suele impedir el uso de índices | `UNION ALL` de dos consultas con índice |
| `NOT IN` con una subconsulta que puede devolver NULL | Devuelve cero filas, en silencio | `NOT EXISTS` |

## Migraciones

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `ALTER TABLE` que agrega una columna `NOT NULL` con valor por defecto a una tabla grande | Reescribe y bloquea la tabla: detiene la aplicación durante el despliegue | Agregarla nullable, rellenar por lotes y recién después fijar `NOT NULL` |
| Índice creado sin `CONCURRENTLY` (PostgreSQL) u `ONLINE` (SQL Server Enterprise) | Bloquea las escrituras mientras dura | `CREATE INDEX CONCURRENTLY`, fuera de una transacción |
| Migración sin camino de vuelta | No se puede revertir el despliegue | Entregar el script de reversa, o decir de forma explícita que solo va hacia delante |
| Columna eliminada o renombrada en la misma entrega que el cambio de código | Las instancias viejas que siguen corriendo no encuentran la columna | Dos fases: primero código que tolere ambas formas, después eliminar |
| Migración de datos en el mismo script que el cambio de esquema | Bloqueo largo, y una falla parcial deja ambos a medias | Scripts separados |
| Migración que no se puede repetir (`CREATE TABLE` sin `IF NOT EXISTS`) | Falla al volver a correrla | Protegerla |
| Relleno en un solo `UPDATE` sobre millones de filas | Crece el registro de transacciones, escala el bloqueo y se corta por tiempo | Lotes en un bucle, con un commit por lote |

## SQL Server

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `WITH (NOLOCK)` agregado | Lecturas sucias: filas sin confirmar, duplicadas o faltantes. No es un arreglo de rendimiento | Quitarlo, o justificarlo para un informe que lo tolere |
| Parámetro `nvarchar` contra una columna `varchar` (típico con `AddWithValue`) | Conversión implícita: el índice no sirve y se recorre la tabla | Declarar el tipo del parámetro |
| Función escalar propia en un `WHERE` o `SELECT` | Se ejecuta por fila y anula el paralelismo | Ponerla en línea, o usar una función de tabla en línea |
| Cursor o bucle `WHILE` sobre filas | Proceso fila por fila donde existe una operación por conjunto | Sentencia por conjunto |
| Falta `SET NOCOUNT ON` en un procedimiento llamado en un bucle | Idas y vueltas de más | Agregarlo |
| `TOP` sin `ORDER BY` | Resultado no determinista | Agregar el orden |
| Orden de columnas de un índice compuesto que no calza con el predicado | El índice no se usa: manda la primera columna | La columna de igualdad primero |
| `MERGE` | Errores conocidos de concurrencia y de corrección según la versión | `UPDATE` y luego `INSERT` explícitos, o `INSERT ... WHERE NOT EXISTS` |

## PostgreSQL

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `CREATE INDEX` dentro de la transacción de una migración | Bloquea las escrituras | `CONCURRENTLY`, y fuera de un bloque de transacción |
| `text`/`varchar` comparado con un parámetro numérico | Conversión implícita: el índice no se usa | Igualar los tipos |
| JSONB consultado sin índice GIN | Recorre todos los documentos | Índice GIN sobre la ruta que de verdad se consulta |
| JSONB para datos con un esquema estable | Sin restricciones ni tipos, y consultas más difíciles | Columnas reales |
| `SERIAL` en una tabla nueva de alto volumen | Se agota el entero en 2.100 millones | `BIGSERIAL` o `identity` |
| Transacción de larga duración | Bloquea el vacuum y la tabla se infla | Transacciones cortas |
| `LIKE '%x%'` | Sin índice, salvo que exista uno de trigramas | Índice GIN con `pg_trgm`, o búsqueda de texto completo |
| Tipo enum modificado | En versiones viejas `ALTER TYPE ... ADD VALUE` no corre dentro de una transacción | Revisar la versión, o usar una tabla de valores |
| `INSERT` que puede competir con otro, sin `ON CONFLICT` | Error de clave duplicada cuando hay dos a la vez | `ON CONFLICT DO UPDATE/NOTHING` con una restricción única |

## MongoDB

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `find` por un campo sin índice | Recorre la colección: lento, y peor a medida que crece | Crear el índice y comprobarlo con `explain` |
| Orden del índice que no calza con la consulta | El índice se usa solo en parte | Regla ESR: primero los campos de igualdad, luego el orden, luego el rango |
| `$lookup` sobre una colección grande | Es un cruce por bucle anidado, sin índice en el otro lado salvo que se cree | Desnormalizar, o asegurar el índice y acotar la entrada |
| `$regex` sin ancla | No puede usar el índice | Anclar con `^`, o búsqueda de texto |
| `find` sin `limit` | Carga la colección entera en la aplicación | Paginar |
| `updateOne` después de un `findOne` | Carrera entre las dos llamadas | `findOneAndUpdate`, o un `$set`/`$inc` atómico |
| `upsert: true` sin índice único en el campo de la consulta | Documentos duplicados cuando hay dos a la vez | Índice único |
| Datos del usuario mezclados en el objeto de la consulta | Inyección: `{"$ne": null}` se salta los filtros. **bloqueante** | Validar los tipos antes de armar la consulta |
| Escritura en varios documentos sin transacción cuando deben ocurrir juntas | Estado a medias | Transacción de sesión, o reunirlo en un solo documento |
| Arreglo que crece sin límite dentro de un documento | Tope de 16 MB por documento, y se reescribe entero en cada agregado | Colección aparte, o agrupar por tramos |
| Cambio de esquema sin validador ni migración | Conviven la forma vieja y la nueva en silencio; falla quien lee el campo que falta | Manejar ambas formas de manera explícita, o migrar |

## Conexiones

- Llamada nueva a la base en un camino muy usado, sin revisar el tamaño del pool: el pool es el límite real de concurrencia.
- Conexión abierta que no se devuelve cuando hay una excepción: el pool se agota tras varias fallas.
- Consulta sin tiempo máximo: una sola consulta lenta retiene una conexión sin límite.
