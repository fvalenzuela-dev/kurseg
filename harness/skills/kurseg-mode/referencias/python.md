# Python

Leer cuando el cambio toca `requirements.txt`, `pyproject.toml` o `*.py`. Deja fuera lo que Black, Ruff o flake8 ya exigen: informa solo lo que un linter no ve. Cada fila es una señal en el diff, su riesgo y el arreglo. La gravedad marcada es el punto de partida; la decide la consecuencia real. Lo que no la indica se clasifica con `comentarios.md`.

## Trampas

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Argumento por defecto mutable: `def f(items=[])`, `d={}` | Se crea una sola vez y se comparte entre todas las llamadas: el estado pasa de una petición a otra | `def f(items=None)` y luego `items = items or []` |
| `except:` o `except Exception:` que registra y sigue | Se traga la falla; el `except` a secas también captura `KeyboardInterrupt` | Capturar la excepción específica; manejarla o relanzarla |
| `raise NewError(str(e))` | Pierde la traza y la causa | `raise NewError(...) from e` |
| Función creada dentro de un bucle que usa su variable (`lambda: i`) | Todas ven el último `i` | `lambda i=i: i`, o `functools.partial` |
| `is` para comparar textos, enteros o cualquier valor | Compara identidad, no igualdad. Funciona por casualidad con enteros chicos y textos internados | `==` |
| Comparar con `None` usando `==` | Un `__eq__` propio puede mentir | `is None` |
| Modificar una lista mientras se recorre | Se salta elementos en silencio | Recorrer una copia, o armar una lista nueva |
| Asumir el orden de un `dict` antes de Python 3.7 | El orden no está definido | Comprobar la versión con que corre |

## Recursos y entrada y salida

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `open()` sin `with` | El archivo queda abierto cuando hay una excepción | `with open(...) as f:` |
| Conexión o cursor de base cerrados a mano | Lo mismo, y además se agota el pool | Gestor de contexto |
| `requests.get` sin `timeout` | `requests` no trae tiempo máximo por defecto: espera para siempre a un servicio pegado | `timeout=(conexión, lectura)` |
| `requests` en un bucle sin sesión | Una conexión TCP nueva por llamada | `requests.Session()` |
| Leer un archivo o un resultado completo en memoria | Revienta con la entrada grande que nadie probó | Leer por partes, o paginar |

## Seguridad

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| SQL armado con f-string, `%`, `.format` o `+` | Inyección de SQL. **bloqueante** | `cursor.execute("... WHERE id = %s", (id,))` con los marcadores del driver |
| `raw()`, `extra()` o `text()` del ORM con datos interpolados | Lo mismo. **bloqueante** | Parámetros enlazados |
| `eval`, `exec` o `pickle.loads` sobre datos externos | Ejecución de código arbitrario. **bloqueante** | `ast.literal_eval`, o JSON |
| `subprocess` con `shell=True` y cualquier dato de fuera | Inyección de comandos. **bloqueante** | Lista de argumentos y `shell=False` |
| `yaml.load` sin un cargador seguro | El documento puede crear objetos | `yaml.safe_load` |
| Ruta armada con datos del usuario | Salida de la carpeta | Validar, resolver y comprobar el prefijo |
| Secreto, token o cadena de conexión en el diff | Credencial en el historial. **bloqueante** | Variable de ambiente; rotar el valor filtrado |
| `verify=False` en una petición TLS | Alguien en el medio puede leer o cambiar el tráfico | Arreglar la cadena de certificados |
| `random` para tokens o identificadores | Predecible | `secrets` |

## Corrección

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| `float` para dinero | El redondeo se va desviando. Ver `reglas-de-negocio.md` | `decimal.Decimal`, con la precisión del contexto fijada |
| `datetime.now()` sin zona horaria | Fecha sin zona; compararla con una que sí la tiene lanza un error | `datetime.now(tz)` explícito |
| Sumar `timedelta` para contar días de calendario | Falla con el cambio de hora | Operaciones a nivel de fecha, o `dateutil.relativedelta` |
| `sorted` sobre tipos mezclados | `TypeError` al ejecutar, con la entrada que nadie probó | Normalizar antes |
| `if x:` cuando `x` puede valer `0`, `""` o `[]` | Descarta valores válidos | `if x is not None:` |

## Concurrencia

- Hilos para trabajo de CPU: el GIL lo ejecuta en serie. Usar `multiprocessing`, o aceptarlo.
- Llamada bloqueante dentro de un `async def`: detiene todo el event loop. Usar el cliente asíncrono, o `run_in_executor`.
- Estado mutable a nivel de módulo en una aplicación web: se comparte entre workers e hilos y hay carreras.
- `asyncio.create_task` sin guardar la referencia: el recolector puede eliminar la tarea a medio camino.

## Django, FastAPI y Flask

| Señal | Riesgo | Sugerencia |
| --- | --- | --- |
| Django: consulta dentro de un bucle sobre un queryset | Una consulta por elemento. Ver `datos-sql.md` | `select_related` / `prefetch_related` |
| Django: `.all()` sobre una tabla que crece | Carga todo | Paginar, o `.iterator()` |
| Vista nueva sin clase de permisos ni `@login_required` | Endpoint abierto. **bloqueante** si expone datos | Autorización explícita |
| FastAPI: cuerpo de la petición tipado como `dict` y no como modelo de Pydantic | Sin validación en el borde | Modelo de Pydantic |
| Modelo de respuesta que devuelve el objeto completo del ORM | Expone campos que el ticket no pidió | Esquema de respuesta explícito |
| `DEBUG = True` en el diff | Trazas y configuración a la vista | `False` en todo lo que se despliega |

## Dependencias

- Entrada nueva en `requirements.txt` sin versión fija o acotada: una publicación ajena puede romper o comprometer la construcción.
- Comparar el nombre del paquete con el oficial, por si es una imitación.
- Una dependencia con muchas otras detrás para una sola función chica: preguntar si hace falta.
