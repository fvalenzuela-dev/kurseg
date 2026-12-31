# Seguridad

Primero anota qué superficies toca el cambio y revisa solo esas. La gravedad indicada es el punto de partida; la decide la consecuencia real.

| Si el cambio toca… | Busca | Gravedad |
| --- | --- | --- |
| una entrada nueva (ruta, controlador, consumidor, tarea) | que tenga el mismo control de acceso que sus vecinas | bloqueante |
| un registro cargado por un id que viene de fuera | que el servidor compruebe que ese usuario puede verlo o cambiarlo, no solo que inició sesión | bloqueante |
| permisos o roles | que se decidan en el servidor y con la sesión, nunca con un valor que manda el cliente (`isAdmin`, `role`, `userId`) | bloqueante |
| un control que se quita o se afloja | que el objetivo del PR lo pida; si no, es hallazgo | importante; bloqueante si hay datos sensibles |
| datos de fuera (formulario, API, archivo, cola, otro servicio) | validación en el borde: tipo, tamaño, rango y formato | importante |
| SQL, comandos, HTML o plantillas armados con datos | parámetros o escape de la herramienta, nunca concatenación | bloqueante |
| una expresión regular armada con datos de fuera, o aplicada a ellos con cuantificadores anidados | que el dato se escape y que el patrón no pueda tardar sin límite con una entrada larga: una sola petición deja un hilo ocupado | importante |
| una ruta de archivo armada con datos | que se normalice y no pueda salir de su carpeta | bloqueante |
| el cuerpo de una petición copiado directo a una entidad | que el cliente no pueda fijar campos que no le corresponden (`role`, `price`) | importante |
| una redirección o una llamada a una URL que viene de fuera | lista de destinos permitidos; que no alcance la red interna | importante; bloqueante si el servidor hace la llamada |
| llamadas a otros servicios | verificación TLS activa (bloqueante si se apaga) y tiempo máximo de espera | importante |
| subida o descarga de archivos | límite de tamaño, tipo validado por contenido, nombre generado en el servidor y permiso para descargar | importante; bloqueante si se guarda con el nombre del cliente |
| lectura de objetos desde datos externos (`pickle`, `ObjectInputStream`, `yaml.load`, XML con entidades externas) | formato de solo datos o cargador seguro | bloqueante |
| JSON de fuera leído con tipos que elige el propio dato (tipado por defecto de Jackson, `TypeNameHandling.All`) | que esté apagado, o limitado a una lista de tipos permitidos: permite ejecutar código en el servidor | bloqueante |
| la comparación de un token o una firma | comparación en tiempo constante, no `==` ni `equals`: el tiempo de respuesta delata cuánto calzó | menor |
| contraseñas, cifrado, firmas, tokens o identificadores | biblioteca estándar del proyecto; aleatorio criptográfico; nada hecho a mano; JWT con firma, algoritmo y vencimiento verificados | bloqueante |
| registros, mensajes de error o respuestas | que no lleven claves, tokens, datos personales ni detalle interno (traza, SQL) hacia el usuario | bloqueante |
| código nuevo que rechaza un acceso (inicio de sesión fallido, permiso denegado, token rechazado) | que el rechazo quede registrado, sin datos sensibles: sin registro, un ataque pasa sin verse | menor |
| claves, tokens o cadenas de conexión escritos en el cambio, también en pruebas y ejemplos | cualquiera es hallazgo: ya quedó en el historial | bloqueante |
| CORS, cabeceras de seguridad, modo depuración, permisos de infraestructura | orígenes explícitos, sin depuración en producción, el permiso más angosto que sirva | importante; bloqueante con `*` y credenciales |
| un `Dockerfile` | un `USER` que no sea root y la imagen base con versión fija, no `latest` | menor |
| dependencias nuevas o actualizadas | que haga falta, que el nombre sea el oficial y no una imitación, y que no tenga una falla conocida que puedas confirmar | menor o importante; imitación sospechada va como duda |

## Al informar

- Di quién podría aprovecharlo, cómo y qué obtendría. Sin eso es una duda.
- Si encuentras un secreto, no lo copies: di archivo, línea y tipo. Recuérdale a la persona que debe revocarse; borrarlo no basta.
- Si el repo es público y la falla es grave y aprovechable, no la publiques: díselo solo a la persona.
