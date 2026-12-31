# Quarkus

Leer cuando `pom.xml` o `build.gradle` nombran `quarkus`. Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

## Reactivo y bloqueante

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| JDBC, `Thread.sleep`, HTTP bloqueante o lectura de archivos dentro de un método que devuelve `Uni`/`Multi` | Bloquea el event loop de Vert.x. Con carga se detiene todo el worker, no solo esa petición | `@Blocking`, o `Uni.createFrom().item(() -> ...).runSubscriptionOn(executor)` |
| `@Blocking` en un método que ya no bloquea | Gasta un hilo de worker por petición | Quitarlo |
| `.await().indefinitely()` en el camino de una petición | Riesgo de bloqueo mutuo y espera sin límite | Componer con operadores de `Uni`, o fijar un tiempo máximo |
| `PanacheEntity` (bloqueante) dentro de un endpoint reactivo | El mismo bloqueo del event loop, más difícil de ver | La variante reactiva, o marcar el endpoint con `@Blocking` |

## Ámbitos de CDI

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Campo de instancia mutable en un bean `@ApplicationScoped` | Se comparte entre todas las peticiones: datos de un usuario llegan a otro | `@RequestScoped`, o una variable local |
| `@Singleton` en vez de `@ApplicationScoped` sin motivo | `@Singleton` no usa proxy: sin interceptores, `@Transactional` puede no aplicar | `@ApplicationScoped`, salvo que haya que evitar el proxy |
| Bean `@RequestScoped` inyectado por constructor en uno `@ApplicationScoped` | Se queda para siempre con la instancia de una petición | Inyectar `Instance<T>` o usar un productor |
| `new` sobre una clase con puntos de inyección | Los campos inyectados quedan en null al ejecutar | Que la construya CDI |

## Transacciones

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `@Transactional` en un método privado, protegido o llamado desde la misma clase | El interceptor nunca corre. Sin error y sin transacción | Método público llamado desde otro bean |
| Excepción comprobada lanzada dentro de `@Transactional` | Por defecto solo se revierte con las no comprobadas: se confirma el estado a medias | `@Transactional(rollbackOn = Exception.class)`, o lanzar una no comprobada |
| Llamada HTTP remota dentro de `@Transactional` | Retiene la conexión a la base mientras dura la llamada: se agota el pool | Llamar fuera de la transacción, o partirla en dos |
| `@Transactional` en un camino de solo lectura | Bloqueo y conexión retenidos sin necesidad | Quitarlo, o `SUPPORTS` |
| Bucle de `persist()` sin `flush()` ni lotes | Crece el contexto de persistencia: memoria y un flush lento al final | Lotes, limpiando cada cierto número |

## Panache y persistencia

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `find`/`list` dentro de un bucle | Una consulta por elemento. Ver `datos-sql.md` | Una sola consulta con `in ?1` y agrupar en memoria |
| `listAll()` sobre una tabla que crece | Carga la tabla entera en memoria | Paginar con `Page.of(...)` |
| Consulta de Panache armada concatenando texto | Inyección por HQL. **bloqueante** | Parámetros `?1` o `:nombre` |
| Asociación lazy leída después de cerrar la transacción | `LazyInitializationException` en producción, no en las pruebas | Fetch join, o convertir a DTO dentro de la transacción |
| Entidad devuelta directo por un endpoint REST | Expone el esquema y los proxies lazy; sorpresas al serializar | DTO explícito |

## Configuración y clientes REST

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `@ConfigProperty` sin valor por defecto y sin documentar | Falla al ejecutar en el ambiente donde falta | `Optional<T>` con un valor por defecto explícito, o documentarla como obligatoria |
| `@RegisterRestClient` nuevo sin tiempos máximos de lectura y conexión | Un servicio lento deja hilos colgados sin límite | `quarkus.rest-client.<nombre>.read-timeout` y `connect-timeout` |
| Llamada remota crítica sin reintento ni alternativa | Una falla breve del otro servicio se vuelve una caída | `@Retry`, `@Fallback`, `@CircuitBreaker` de MicroProfile Fault Tolerance |
| Secreto escrito en `application.properties` | Credencial en el repo, para siempre en el historial. **bloqueante** | Variable de ambiente o gestor de secretos |

## Capa REST

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Excepción que escapa sin un `ExceptionMapper` | La traza y el detalle interno llegan al cliente | `ExceptionMapper` que devuelva una respuesta limpia |
| Parámetro DTO sin `@Valid` | Las validaciones del DTO nunca corren | Agregar `@Valid` al parámetro |
| Endpoint nuevo sin `@RolesAllowed` o equivalente | Endpoint abierto. **bloqueante** si expone datos | Autorización explícita, y comprobar que calza con el ticket |
| `@PathParam` usado directo en una consulta o una ruta de archivo | Inyección o salida de la carpeta | Validar y parametrizar |
| Devuelve 200 con un cuerpo de error | El cliente no distingue el éxito | El código de estado correcto |

## Imagen nativa

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Reflexión, proxy dinámico o `Class.forName` nuevos | Funciona en JVM y falla solo en la compilación nativa | `@RegisterForReflection` en la clase afectada |
| Archivo de recursos nuevo cargado desde el classpath | No entra en la imagen nativa | Registrarlo en `resources-config` o `quarkus.native.resources.includes` |

## Registros

- El cuerpo de la petición o de la respuesta de un endpoint con datos personales no se registra. Ver `reglas-de-negocio.md`.
- `log.info` dentro de un bucle sobre una colección: inunda el registro. Una sola línea con el total.
- `e.printStackTrace()`: se salta la configuración de registros. Usar el logger inyectado.
