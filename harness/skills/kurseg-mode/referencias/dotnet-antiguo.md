# .NET antiguo

Leer cuando el cambio toca `*.csproj`, `packages.config`, `Web.config` o `Global.asax`. Cubre .NET Framework (WebForms, MVC 5, WebAPI 2) y versiones viejas de .NET Core. Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

**Idioma:** en .NET antiguo se permite el español en identificadores, comentarios, registros y textos. No lo informes como hallazgo. Ver «Idioma» en `reglas-de-negocio.md`.

## Async

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `.Result` o `.Wait()` sobre un Task en ASP.NET (Framework) | Bloqueo mutuo: la continuación necesita el contexto de la petición, que el hilo bloqueado retiene. Se cuelga con carga, no en las pruebas | `await` en toda la cadena |
| `async void` en algo que no es un manejador de eventos | Las excepciones no se pueden capturar y botan el proceso | `async Task` |
| `Task.Run` envolviendo una llamada síncrona en una petición web | Gasta un hilo del pool sin ganar nada en un servidor | Llamarla directo, o hacer la entrada y salida realmente asíncrona |
| `Monitor` manual alrededor de un `await` | Bloqueo mutuo | `SemaphoreSlim.WaitAsync` |
| Falta `ConfigureAwait(false)` en código de biblioteca | Alimenta el bloqueo mutuo de la primera fila | `ConfigureAwait(false)` en bibliotecas sin interfaz |
| Tarea lanzada sin `await` ni continuación | Las excepciones se pierden y el trabajo puede no terminar | Esperarla, o registrar la falla de forma explícita |

## Recursos

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `new HttpClient()` por llamada o dentro de un bucle | Se agotan los sockets: quedan en TIME_WAIT y la aplicación deja de conectar a los minutos | Un `HttpClient` estático, o `IHttpClientFactory` |
| `HttpClient` sin `Timeout` | Por defecto son 100 s: un servicio pegado retiene hilos | Tiempo máximo explícito |
| `SqlConnection`, `SqlCommand`, `SqlDataReader` o `FileStream` fuera de un `using` | Fuga cuando hay una excepción: se agota el pool de conexiones | Bloque `using` |
| Campo `IDisposable` en una clase que no implementa `IDisposable` | Nunca se libera | Implementar la cadena de dispose |
| `Dispose()` llamado a mano en vez de `using` | Se salta si hay una excepción | `using` |

## Acceso a datos

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| SQL armado concatenando o interpolando cualquier dato | Inyección de SQL. **bloqueante** | `cmd.Parameters.Add` con un `SqlDbType` explícito |
| `AddWithValue` sobre una columna `varchar` | Infiere `nvarchar`: conversión implícita que anula el índice. Consulta lenta y sin error | `Add("@p", SqlDbType.VarChar, largo).Value = ...` |
| Consulta o `SaveChanges` dentro de un `foreach` | Una consulta por elemento. Ver `datos-sql.md` | Una sola consulta, o lotes |
| Propiedad de navegación lazy de EF leída después de cerrar el contexto | `ObjectDisposedException`, o una consulta por elemento | `Include(...)`, o proyectar a un DTO |
| `ToList()` antes de `Where()` | Carga la tabla entera en memoria y recién ahí filtra | Filtrar antes de materializar |
| `IQueryable` devuelto por un repositorio | La consulta se ejecuta donde esté quien la usa, fuera del contexto previsto | Devolver `IEnumerable`/`List` ya materializado |
| `TransactionScope` envolviendo una llamada remota | Escala a transacción distribuida y retiene bloqueos | Abarcar solo el trabajo de la base |

## Excepciones

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `catch (Exception) { }`, o un catch que solo registra y sigue | Se traga la falla | Manejarla o relanzarla |
| `throw ex;` | Reinicia la traza en esa línea y se pierde el origen | `throw;` |
| Mensaje de excepción o traza devueltos al cliente | Expone rutas y detalle interno | Mensaje genérico hacia fuera, detalle al registro |
| `catch` usado como control de flujo, por ejemplo al convertir un texto | Las excepciones son caras y esconden errores reales | `TryParse` |

## Capa web (MVC, WebForms, WebAPI)

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Acción POST sin `[ValidateAntiForgeryToken]` | CSRF. **bloqueante** si la acción cambia estado | Agregar el token, o documentar por qué queda exenta |
| Acción nueva sin `[Authorize]` en un controlador sin autorización global | Endpoint abierto | `[Authorize]` explícito con el rol que corresponde |
| Enlace del modelo directo a una entidad (`Bind` sobre todas las propiedades) | El cliente fija campos que el formulario nunca mostró, como `IsAdmin` o `Monto` | ViewModel explícito, o `[Bind(Include = ...)]` |
| `ModelState.IsValid` sin revisar antes de usar el modelo | Los atributos de validación nunca corren | Revisarlo y devolver 400 |
| `Response.Write` o `@Html.Raw` con datos del usuario | XSS. **bloqueante** | Codificarlos: `@Html.Encode` o el escape por defecto de Razor |
| WebForms: `EnableViewStateMac="false"`, o ViewState con datos sensibles | Estado que el cliente puede alterar | No desactivar el MAC; dejar los secretos fuera del ViewState |
| `Server.MapPath` o una ruta de archivo armada con datos del usuario | Salida de la carpeta. **bloqueante** | Validar contra una lista permitida y normalizar |

## Configuración

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Cadena de conexión o contraseña en `Web.config` | Credencial en el historial del repo. **bloqueante** | Variable de ambiente, o `configSource` hacia un archivo sin versionar |
| `customErrors mode="Off"` | Pantalla de error con trazas en producción | `RemoteOnly` u `On` |
| `debug="true"` en `compilation` | Lento y expone detalle | `false` en todo lo que se despliega |

## Detalles del lenguaje

- Comparar un `string` con `==` cuando la cultura importa: usar `StringComparison.Ordinal` para identificadores y `OrdinalIgnoreCase` para claves sin distinción de mayúsculas. Comparar un RUT o un código según la cultura es un error latente.
- `decimal` para dinero, nunca `double` ni `float`. Ver `reglas-de-negocio.md`.
- `DateTime.Now` en un servidor: zona ambigua. Usar `DateTimeOffset` o un `TimeZoneInfo` explícito.
- Advertencia de nulos silenciada con `!`: comprobar que el valor de verdad no puede ser nulo ahí.
