# Java 8 con Spring antiguo

Leer cuando `pom.xml` o `build.gradle` muestran `spring` con Java 8 (`<source>1.8`, Spring 4.x/5.x, Spring Boot 1.x/2.x). Estos proyectos no suelen tener análisis estático en la CI: la revisión es la única red. Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

## Proxies de Spring

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `@Transactional` en un método privado, `final` o `static` | El proxy no puede interceptarlo. Sin transacción y sin error | Método público y no final |
| Método `@Transactional` llamado desde otro método de la misma clase | La llamada interna se salta el proxy. Es el error silencioso más común en estos proyectos | Mover el método a otro bean, o inyectarse a sí mismo |
| Lo mismo con `@Async`, `@Cacheable`, `@PreAuthorize` | La anotación queda de adorno | El mismo arreglo |
| `@Transactional` con una excepción comprobada lanzada dentro | Por defecto solo se revierte con las no comprobadas: se confirma el estado a medias | `@Transactional(rollbackFor = Exception.class)` |
| `@Transactional(readOnly = true)` en un método que escribe | Según el driver, se ignora en silencio o falla al hacer flush | Quitar `readOnly` |

## Concurrencia y estado compartido

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `SimpleDateFormat` como campo estático o de instancia de un bean singleton | No es seguro entre hilos: fechas erróneas o excepciones con carga, de forma intermitente | `DateTimeFormatter`, o una instancia nueva por llamada |
| `Calendar` compartido | Lo mismo | `java.time` |
| Campo mutable en un `@Service`/`@Component` (singleton por defecto) | El estado se mezcla entre peticiones simultáneas | Variable local, o `@Scope("prototype")` |
| `HashMap` como campo de caché | Se corrompe y puede quedar en un bucle infinito al redimensionarse | `ConcurrentHashMap` |
| `Random` o `StringBuilder` compartidos entre hilos | La misma clase de error | Una instancia por llamada, o el equivalente seguro entre hilos |

## SQL y persistencia

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| SQL o HQL armado concatenando datos del usuario | Inyección de SQL. **bloqueante** | `PreparedStatement` con `?`, o parámetros con nombre |
| `Statement` en vez de `PreparedStatement` | Lo mismo, y además no reutiliza el plan | `PreparedStatement` |
| `JdbcTemplate.queryForObject` en una consulta que puede no devolver filas | `EmptyResultDataAccessException`, que casi nunca se captura | `query(...)` que devuelve una lista, y revisar si viene vacía |
| Llamada al repositorio dentro de un bucle | Una consulta por elemento. Ver `datos-sql.md` | Una sola consulta con `IN` |
| Asociación lazy tocada fuera de la transacción | `LazyInitializationException` solo en producción | Fetch join, o proyección a DTO dentro de la transacción |
| `@OneToMany` sin `fetch = LAZY` | Carga todo el grafo en cada lectura | `LAZY` explícito |

## Recursos y excepciones

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `Connection`, `Statement`, `ResultSet`, stream o reader cerrados a mano, o sin cerrar | Fuga cuando hay una excepción: el pool se agota tras varias fallas | try-with-resources |
| `catch (Exception e) {}`, o un catch que solo registra y sigue | Se traga la falla y quien llamó continúa con datos malos | Manejarla, o relanzarla envuelta |
| `catch (Exception e)` donde se lanza un tipo específico | También captura `RuntimeException` y esconde errores reales | Capturar el tipo específico |
| `throw new RuntimeException(e.getMessage())` | Pierde la traza | `new RuntimeException(msg, e)` |
| Mensaje de excepción con datos del usuario devuelto al cliente | Fuga de datos personales | Mensaje genérico hacia fuera, detalle al registro |

## Usos de Java 8

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `Optional` como campo o como parámetro | No es su propósito; suma el caso del `Optional` nulo | Solo como tipo de retorno |
| `optional.get()` sin `isPresent()` | `NoSuchElementException` | `orElseThrow`, `orElse`, `map` |
| `.stream()` sobre una lista chica dentro de un bucle muy usado | Asigna memoria donde un bucle simple es más claro y rápido | Bucle simple |
| Stream con efectos secundarios en `map`/`filter` | Se rompe al pasar a paralelo y cuesta leerlo | `forEach`, o reestructurar |
| `parallelStream()` | Usa el ForkJoinPool común y deja sin hilos a otras tareas; casi nunca conviene en una aplicación web | Secuencial |
| `equals` redefinido sin `hashCode`, o al revés | Falla en `HashMap`/`HashSet`, en silencio | Redefinir ambos |
| `==` para comparar `String`, `Integer` o `Long` | Funciona bajo 128 en enteros envueltos y falla sobre eso: intermitente | `.equals()` |
| `int`, `float` o `double` para un monto de dinero | Desborde y pérdida de precisión | `BigDecimal`. Ver `reglas-de-negocio.md` |

## Armado de Spring

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `@Autowired` en un campo | No se puede probar sin reflexión, esconde dependencias obligatorias y permite ciclos | Inyección por constructor |
| `@Component` nuevo en un paquete fuera de la base configurada | El bean nunca se crea: `NoSuchBeanDefinition` al arrancar | Comprobar que el component scan lo cubre |
| `@Value` sin valor por defecto en una propiedad nueva | Falla al arrancar en el ambiente donde falta | `@Value("${prop:default}")`, o documentarla |
| Endpoint nuevo sin `@PreAuthorize` ni configuración de seguridad que lo cubra | Endpoint abierto. **bloqueante** si expone datos | Autorización explícita |
| CSRF desactivado en el diff | Abre la aplicación a peticiones desde otros sitios | Preguntar el motivo de forma explícita |

## Registros

- `log.debug("..." + obj)`: concatena aunque debug esté apagado. Usar `log.debug("... {}", obj)`.
- `e.printStackTrace()`: se salta la configuración de registros y en producción no llega a ninguna parte.
- Datos personales en los registros: **bloqueante**. Ver `reglas-de-negocio.md`.
