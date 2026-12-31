# Reglas de negocio

Leer siempre. Aquí es donde suele fallar una revisión: el código compila, las pruebas pasan y la regla sigue mal. La gravedad marcada es el punto de partida, salvo donde dice «sin excepción».

## Criterios de aceptación

Por cada criterio de aceptación del ticket, llega a uno de estos tres resultados y a ningún otro:

| Resultado | Exige |
| --- | --- |
| `cubierto en archivo:línea` | ubicaste el código que lo implementa |
| `parcial en archivo:línea (<qué falta>)` | está implementado, pero queda un caso sin manejar |
| `NO cubierto` | buscaste en el diff y nada lo implementa |

Nunca «parece cubierto»: si no puedes señalar una línea, es `NO cubierto`.

Revisa también al revés: comportamiento que el diff cambia y que el ticket no pidió. Un PR que hace más de lo pedido no es un regalo.

**Cuando el PR y el ticket no calzan, es una `consulta`**, no un hallazgo con gravedad ni una `duda`. Todo criterio `NO cubierto` o `parcial`, todo cambio fuera del alcance del ticket y toda diferencia entre la clave del ticket en la rama y en el PR se escribe como pregunta al autor, se publica y no cambia el veredicto. Puede haber una razón que la revisión no ve: un alcance acordado fuera del ticket, o un criterio movido a otro.

El ticket es un issue en GitHub y una tarjeta de Jira en GitLab: el playbook dice cómo ubicarlo. Si el PR nombra un ticket y no puedes leerlo, revisa contra su descripción y dilo en la respuesta.

### Sin ticket

Si ni el título, ni la descripción, ni la rama, ni los commits nombran un ticket, publica un solo hallazgo `menor`, sin `archivo`. No bloquea ni cambia el veredicto, y la revisión del código sigue igual contra la descripción.

- **`titulo`:** siempre el mismo, para que no se repita al revisar de nuevo: `Sin issue asociado` en GitHub, `Sin tarjeta de Jira asociada` en GitLab.
- **`cuerpo`:** el cambio no está asociado a ningún issue (o tarjeta de Jira). Sin eso, el tiempo trabajado no queda registrado en ninguna parte y después no hay cómo demostrarlo: el trabajo se mide por los issues o tarjetas cerrados.
- **`sugerencia`:** en GitHub, enlazar el issue en la descripción (`Closes #<número>`); en GitLab, poner la clave de la tarjeta en el título del MR. Si no existe, crearlo.

## Señales en la regla

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Número o texto mágico en una condición (`if (tipo == 3)`, `estado.equals("A")`) | La regla de negocio queda enterrada en el código, invisible para quien venga después | Constante con nombre o enum; a configuración o a una tabla si cambia por producto |
| Condición invertida respecto del ticket (`>=` donde el criterio dice «mayor a») | Falla justo en el límite, el caso que nadie prueba | Escribir el límite de forma explícita y alinearlo con el criterio |
| Regla duplicada en dos capas (validador y servicio) | Las copias se separan: se arregla una y la otra no | Una sola fuente; la otra capa delega |
| Validación agregada solo en el frontend | Se salta llamando directo a la API | Repetir la validación en el servidor |
| Regla nueva sin prueba | Sin red para lo que el ticket pidió | Al menos una prueba por criterio de aceptación |
| Regla aplicada antes de comprobar la autorización | Quien no corresponde puede provocar el efecto | Autorizar primero, aplicar después |

## Casos a revisar en cada regla

Pregúntalos sobre la lógica que cambió. Cada uno que el código no maneje y el criterio implique es un hallazgo.

- **Nulo o ausente:** qué pasa cuando el campo falta, no solo cuando viene vacío.
- **Cero y negativo:** montos, cantidades, porcentajes. ¿Puede haber una prima negativa?
- **Colección vacía:** ¿el camino sin elementos devuelve lo correcto, o divide por `size()`?
- **Límite:** `>` o `>=` en la fecha exacta, el monto exacto, la edad exacta.
- **Dos a la vez:** dos peticiones cambian la misma entidad. ¿Hay versión o bloqueo, o gana la última en silencio?
- **Repetición:** reintento de la misma petición. ¿Duplica el registro o el cobro?

## Seguros y finanzas

Se repiten y salen caros cuando se pasan.

| Área | Qué revisar |
| --- | --- |
| **Dinero** | Nunca `float`/`double` para montos: `BigDecimal` (Java), `decimal` (.NET), `Decimal`/`numeric` (Python y SQL). El redondeo va explícito: `setScale(2, RoundingMode.HALF_UP)` o su equivalente. Sin `RoundingMode`, lanza un error o trunca en silencio. |
| **Comparar dinero** | `BigDecimal.equals` compara también la escala: `1.0 != 1.00`. Usar `compareTo(...) == 0`. |
| **Porcentajes** | ¿El valor es 0,15 o 15? Revisar donde se escribe y cada lugar donde se lee. |
| **Fechas de vigencia** | Fin incluido o excluido. Una póliza que termina «el 31», ¿cubre el 31? Un día de diferencia cuesta un siniestro. |
| **Retroactividad** | Fechas de vigencia en el pasado. ¿Se permite, y contra qué «hoy»? |
| **Zonas horarias** | Servidor en UTC y hora local de Chile. `LocalDate.now()` sin zona usa la de la JVM. Zona explícita. |
| **Cambio de hora** | Chile cambia la hora. La diferencia en días nunca se calcula con horas: usar tipos de fecha. |
| **RUT** | Validar el dígito verificador y normalizar (sin puntos, K mayúscula) antes de comparar o guardar. No tratarlo como número. |
| **Suma de montos** | Redondear cada ítem y sumar da otro total que sumar y redondear. Lo decide el ticket; el código debe ser explícito. |
| **Prorrateo** | 360, 365 o días reales. Debe calzar con lo que definió el negocio. |
| **Estados** | Estados de póliza y de siniestro. ¿La transición nueva es válida desde todos los estados que pueden llegar a ella? Busca la condición que falta. |

## Datos sensibles

Exponer datos sensibles es **bloqueante, sin excepción**, en cualquier lenguaje, en frontend o backend y en cualquier ambiente. No baja a importante porque «es solo dev o qa», «es temporal», «es para depurar» o «el endpoint es interno».

**Qué es dato sensible:** RUT, nombre, dirección, teléfono, correo, fecha de nacimiento, datos de salud, declaraciones de salud, beneficiarios, montos de póliza, prima o siniestro, datos bancarios o de tarjeta, número de póliza asociado a una persona, credenciales, tokens y sesiones, y datos internos de infraestructura (ver «Secretos» y «Configuración sensible»).

**Dónde no puede aparecer:**

| Canal | Ejemplos |
| --- | --- |
| Registros y trazas | `log.info(cliente)`, `console.log(response)`, un objeto completo serializado en un registro, trazas de monitoreo con el contenido de la petición |
| Mensajes de error al cliente | Una excepción con datos del usuario o detalle interno (traza, SQL, nombre de tabla) que llega a la respuesta o a la pantalla |
| URL | RUT o correo en `GET /clientes?rut=...`: termina en los registros de acceso, el historial del navegador y las herramientas de analítica |
| Respuestas de API | Endpoint nuevo o modificado que devuelve más campos de los que el ticket necesita (la entidad completa en vez de un DTO) |
| Navegador | Dato sensible o token en `localStorage`, `sessionStorage` o una cookie sin `HttpOnly`/`Secure`; en `console.*`; en atributos del DOM; en el estado serializado al renderizar en el servidor; o mostrado sin enmascarar cuando el ticket no lo pide |
| Paquete del frontend | Claves, secretos o URL internas en variables `VITE_*`, `NEXT_PUBLIC_*` o `REACT_APP_*`, o en el código: todo lo que entra al paquete es público |
| Terceros | Envío a analítica, gestores de etiquetas, monitoreo (Sentry, Datadog) o servicios externos sin anonimizar |
| Repositorio | Datos de prueba, volcados, CSV o pruebas con datos reales de clientes |

Sugerencia en todos los casos: DTO con solo los campos necesarios; enmascarar (`12.***.***-K`); mover el identificador al cuerpo o a una ruta opaca; registrar un id técnico en vez del dato; mensaje genérico al cliente y detalle solo en el registro interno; datos sintéticos en las pruebas.

## Higiene del código

Estas tres revisiones corren siempre, también cuando la referencia del lenguaje ya trae su parte de secretos o configuración: cubren lo que esa no vio y los archivos que no calzan con ningún lenguaje (YAML, Dockerfile, scripts).

### Idioma

Todo lo que el diff agrega o modifica va en **inglés**: nombres de clases, métodos, variables y archivos, comentarios, docstrings, registros, textos y mensajes (también los que ve el usuario final) y mensajes de commit.

| Señal | Riesgo | Gravedad |
| --- | --- | --- |
| Comentario, docstring, registro o nombre de clase, método, variable o archivo en español | No sigue la convención en inglés del código | importante |
| Término de negocio en español en un identificador (`poliza`, `prima`, `siniestro`, `cobertura`), aunque el resto del código ya lo use así | Perpetúa la mezcla de idiomas; lo nuevo usa el término en inglés (`policy`, `premium`, `claim`, `coverage`) | importante |
| Backend: texto para el usuario en español (mensaje de error, respuesta de API, notificación) | Lo mismo, y además impide traducir más adelante | importante |
| Mensaje de commit en español | Lo mismo, y queda en el historial | menor |

En la sugerencia, da la traducción concreta: `calcularPrima` → `calculatePremium`.

**Excepción, frontend:** los textos que ve el usuario pueden ir en español y no son hallazgo: etiquetas y textos de pantalla, mensajes al usuario (errores, confirmaciones, validaciones de formulario), notificaciones al cliente (avisos, correos o SMS que arma el frontend), textos de ayuda y archivos de traducción. Siguen en inglés los identificadores, nombres de archivo, comentarios y registros.

Un proyecto es de frontend si el repo o el archivo tocado calza con alguna de estas señales: `package.json` con `react`, `react-dom`, `next`, `@angular/core`, `vue` o `svelte`; archivos `*.tsx`, `*.jsx`, `*.vue`, `*.svelte` o plantillas `*.html`; o archivos de traducción (`locales/`, `i18n/`, `*.json` de traducciones). En un PR mixto, la excepción vale solo para los archivos del frontend.

**Excepción, .NET antiguo:** se permite el español en todo y el idioma nunca es hallazgo: identificadores (incluidos los términos de negocio como `poliza`, `prima` o `siniestro`), comentarios, registros y textos para el usuario. Se reconoce por `*.csproj`, `*.sln`, `packages.config`, `Web.config`, `Global.asax` y archivos `*.cs`, `*.vb`, `*.aspx` o `*.cshtml`. En un PR mixto, la excepción vale solo para los archivos del proyecto .NET.

Ninguna de las dos excepciones relaja «Datos sensibles» ni «Secretos».

**No aplica** a los datos de prueba que reflejan datos reales en español (RUT, nombres, direcciones), ni a los valores fijados por un sistema externo o un contrato que el diff no controla (columnas de una tabla existente, campos de una API de terceros). Informa solo las líneas que el diff agrega o modifica, no el código que ya estaba en español.

### Secretos

Cualquier credencial, token, clave de API, contraseña, cadena de conexión, certificado o llave privada escrita en el diff (código, configuración, pruebas, datos de prueba) es **bloqueante, sin excepción**, aunque «sea de prueba» o «se vaya a rotar después»: ya quedó en el historial de git.

Incluye los valores de un `.env` versionado; archivos de configuración (`application.properties`, `appsettings.json`, `Web.config`, `.yml`) con secretos en texto plano; tokens fijos en cabeceras de pruebas; llaves privadas (`BEGIN PRIVATE KEY`, `BEGIN RSA PRIVATE KEY`); contraseñas dentro de cadenas de conexión; y claves de API de terceros (nube, pasarelas de pago, mensajería).

### Configuración sensible

Información de infraestructura o de ambiente fija en el código, en vez de ir en configuración externa, es hallazgo aunque no sea un secreto.

| Señal | Riesgo | Gravedad |
| --- | --- | --- |
| IP interna, nombre de servidor o URL de ambiente (dev, qa, prod) fija en el código | Se rompe al pasar de un ambiente a otro; muestra la topología interna si el repo se filtra | importante; bloqueante si expone infraestructura de producción |
| Nombre real de una base, esquema o tabla de producción fijo fuera de la capa de configuración | Amarra el código a un ambiente | importante |
| Interruptor de funcionalidad con el valor de producción fijo en el código, en vez de leerse de la configuración | No se puede apagar sin desplegar | importante |

Sugerencia en todos los casos: variable de ambiente, gestor de secretos o configuración por ambiente que no se versiona con datos reales.
