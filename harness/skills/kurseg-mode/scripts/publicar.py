#!/usr/bin/env python3
"""Publica en un PR (GitHub) o MR (GitLab) los hallazgos de una revisión.

El modelo redacta; este script hace lo mecánico: limpia el texto, calcula dónde
va cada comentario, evita repetir lo ya publicado y publica. También responde y
reabre los hilos propios que una verificación encontró sin corregir.

    publicar.py hallazgos.json             muestra qué publicaría, sin tocar nada
    publicar.py hallazgos.json --aplicar   publica

Formato de hallazgos.json: ver referencias/comentarios.md.
Funciona con Python 3.9 y sin dependencias. Usa `gh` o `glab` ya autenticados.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

GRAVEDADES = {
    "bloqueante": ("⛔", "Bloqueante"),
    "importante": ("❗", "Importante"),
    "menor": ("🔸", "Menor"),
    "duda": ("❓", "Duda"),
    "consulta": ("💬", "Para consultar"),
    "preexistente": ("🕰️", "Preexistente"),
}
BLOQUEAN = {"bloqueante", "importante"}
PREGUNTAN = {"duda", "consulta"}
MAX_CUERPO = 4000
MAX_HILOS = 30
ESPACIO_INVISIBLE = "\u200b"
MAX_RESPUESTAS_POR_HILO = 2
MARCA = re.compile(r"<!-- kurseg:([0-9a-f]{16}|nota:[0-9a-f]{8}) -->")
MARCA_RESPUESTA = re.compile(r"<!-- kurseg:resp:([0-9a-f]{16}):([0-9a-f]{8}) -->")
RESULTADOS = {
    "parcial": "Corrección parcial",
    "resuelto sin corregir": "Sigue sin corregir",
}

CIERRE = {
    "corregir": "**👉 Cuando lo corrijas, resuelve este hilo.** Si no estás de acuerdo o tienes dudas, responde y déjalo abierto para conversarlo.",
    "responder": "**👉 Responde aquí y luego resuelve este hilo.** Si necesitas conversarlo, déjalo abierto.",
    "opcional": "Si lo corriges, resuelve este hilo. Si no aplica, responde por qué.",
}


class ErrorDeUso(Exception):
    pass


# ---------- texto ----------

def neutralizar(texto):
    """Deja el texto sin comandos ni menciones que la plataforma pueda ejecutar."""
    texto = "\n".join(str(texto).splitlines())
    texto = re.sub(r"(?m)^(\s*)/", r"\1" + ESPACIO_INVISIBLE + "/", texto)
    texto = re.sub(r"&(?:#0*64|#x0*40|commat);", "@", texto, flags=re.IGNORECASE)
    texto = re.sub(r"(?<![A-Za-z0-9_])@(?=[\w.-])", "@" + ESPACIO_INVISIBLE, texto)
    texto = texto.replace("<!--", "<" + ESPACIO_INVISIBLE + "!--")
    return texto


def huella(hallazgo):
    base = "|".join([
        str(hallazgo.get("archivo") or ""),
        str(hallazgo.get("linea") or ""),
        " ".join(str(hallazgo["titulo"]).lower().split()),
    ])
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def marcas_en(textos):
    encontradas = set()
    for texto in textos:
        encontradas.update(MARCA.findall(texto or ""))
    return encontradas


def armar_cuerpo(hallazgo, en_linea):
    emoji, nombre = GRAVEDADES[hallazgo["gravedad"]]
    partes = ["### %s %s · %s" % (emoji, nombre, neutralizar(hallazgo["titulo"]).replace("\n", " "))]
    if not en_linea and hallazgo.get("archivo"):
        lugar = hallazgo["archivo"]
        if hallazgo.get("linea"):
            lugar += ":%s" % hallazgo["linea"]
        partes.append("📍 `%s`" % lugar.replace("`", ""))
    texto = neutralizar(hallazgo["cuerpo"]).strip()
    if hallazgo.get("sugerencia"):
        texto += "\n\n**Sugerencia:** " + neutralizar(hallazgo["sugerencia"]).strip()
    if hallazgo.get("otros"):
        lugares = ", ".join("`%s`" % str(o).replace("`", "") for o in hallazgo["otros"][:10])
        texto += "\n\n<sub>Otros lugares: %s</sub>" % neutralizar(lugares)
    if len(texto) > MAX_CUERPO:
        texto = texto[:MAX_CUERPO].rstrip() + "…"
    partes.append("")
    partes.append(texto)
    gravedad = hallazgo["gravedad"]
    if gravedad in PREGUNTAN:
        cierre = CIERRE["responder"]
    elif gravedad in BLOQUEAN:
        cierre = CIERRE["corregir"]
    else:
        cierre = CIERRE["opcional"]
    partes.extend(["", cierre, "", "<!-- kurseg:%s -->" % huella(hallazgo)])
    return "\n".join(partes)


def armar_respuesta(respuesta, hilo, commit):
    """La respuesta que se deja en un hilo que la verificación encontró sin corregir."""
    titulo = neutralizar(hilo.get("titulo") or "").replace("\n", " ")
    texto = neutralizar(respuesta["cuerpo"]).strip()
    if len(texto) > MAX_CUERPO:
        texto = texto[:MAX_CUERPO].rstrip() + "…"
    cierre = CIERRE["responder" if hilo.get("gravedad") in PREGUNTAN else "corregir"]
    return "\n".join([
        "### 🔁 %s · %s" % (RESULTADOS[respuesta["resultado"]], titulo), "", texto, "", cierre, "",
        "<sub>Verificado en `%s`.</sub>" % commit[:8], "",
        "<!-- kurseg:resp:%s:%s -->" % (hilo["marca"], commit[:8]),
    ])


# ---------- diff ----------

ENCABEZADO_TROZO = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def lineas_de_trozos(texto):
    """De los trozos (`@@ … @@`) de un archivo: {línea nueva: línea vieja o None si es agregada}."""
    lineas = {}
    vieja = nueva = None
    for fila in texto.splitlines():
        cabeza = ENCABEZADO_TROZO.match(fila)
        if cabeza:
            vieja, nueva = int(cabeza.group(1)), int(cabeza.group(2))
            continue
        if nueva is None or fila.startswith("\\"):
            continue
        if fila.startswith("+"):
            lineas[nueva] = None
            nueva += 1
        elif fila.startswith("-"):
            vieja += 1
        else:
            lineas[nueva] = vieja
            vieja += 1
            nueva += 1
    return lineas


def archivos_de_diff(texto):
    """De un diff completo: {ruta nueva: {línea nueva: línea vieja o None}}. Omite los borrados."""
    archivos = {}
    for bloque in re.split(r"(?m)^diff --git ", texto)[1:]:
        ruta = re.search(r"(?m)^\+\+\+ (?:b/)?(.+)$", bloque)
        if not ruta or ruta.group(1).strip() == "/dev/null":
            continue
        inicio = re.search(r"(?m)^@@ ", bloque)
        trozos = bloque[inicio.start():] if inicio else ""
        archivos[ruta.group(1).strip().strip('"')] = lineas_de_trozos(trozos)
    return archivos


def ubicar_archivo(nombre, rutas):
    """La ruta del diff que corresponde a `nombre`: igual, o la única que termina en /nombre."""
    if not nombre:
        return None
    if nombre in rutas:
        return nombre
    candidatas = [r for r in rutas if r.endswith("/" + nombre)]
    return candidatas[0] if len(candidatas) == 1 else None


# ---------- plan ----------

def validar(datos):
    if not isinstance(datos.get("pr"), int):
        raise ErrorDeUso("falta `pr` (número del PR o MR)")
    if not re.fullmatch(r"[0-9a-f]{7,40}", str(datos.get("commit", ""))):
        raise ErrorDeUso("falta `commit`: el último commit del PR que se revisó")
    for i, h in enumerate(datos.get("hallazgos", []), 1):
        if h.get("gravedad") not in GRAVEDADES:
            raise ErrorDeUso("hallazgo %d: `gravedad` debe ser una de %s" % (i, ", ".join(GRAVEDADES)))
        for campo in ("titulo", "cuerpo"):
            if not str(h.get(campo) or "").strip():
                raise ErrorDeUso("hallazgo %d: falta `%s`" % (i, campo))
        if h.get("linea") is not None and not isinstance(h["linea"], int):
            raise ErrorDeUso("hallazgo %d: `linea` debe ser un número" % i)
    for i, r in enumerate(datos.get("respuestas", []), 1):
        if not re.fullmatch(r"[0-9a-f]{16}", str(r.get("hilo", ""))):
            raise ErrorDeUso("respuesta %d: `hilo` debe ser la `marca` que entrega hilos.py" % i)
        if r.get("resultado") not in RESULTADOS:
            raise ErrorDeUso("respuesta %d: `resultado` debe ser uno de %s" % (i, ", ".join(RESULTADOS)))
        if not str(r.get("cuerpo") or "").strip():
            raise ErrorDeUso("respuesta %d: falta `cuerpo`" % i)


def planificar(datos, archivos, ya_publicadas):
    """Decide qué se publica y dónde. No toca la red."""
    plan = []
    vistas = set(ya_publicadas)
    for h in datos.get("hallazgos", []):
        marca = huella(h)
        if marca in vistas:
            plan.append({"accion": "omitir", "motivo": "ya publicado", "hallazgo": h})
            continue
        vistas.add(marca)
        if sum(1 for p in plan if p["accion"] in ("linea", "general")) >= MAX_HILOS:
            plan.append({"accion": "omitir", "motivo": "tope de %d hilos" % MAX_HILOS, "hallazgo": h})
            continue
        ruta = ubicar_archivo(h.get("archivo"), archivos)
        linea = h.get("linea")
        if ruta and linea in archivos[ruta]:
            plan.append({"accion": "linea", "ruta": ruta, "linea": linea,
                         "linea_vieja": archivos[ruta][linea], "hallazgo": h,
                         "cuerpo": armar_cuerpo(h, True)})
        else:
            plan.append({"accion": "general", "hallazgo": h, "cuerpo": armar_cuerpo(h, False)})
    nota = str(datos.get("nota") or "").strip()
    if nota:
        marca = "nota:" + datos["commit"][:8]
        if marca in vistas:
            plan.append({"accion": "omitir", "motivo": "nota ya publicada para este commit", "hallazgo": {"titulo": nota}})
        else:
            plan.append({"accion": "nota", "cuerpo": "%s\n\n<sub>Revisado en `%s`.</sub>\n\n<!-- kurseg:%s -->"
                         % (neutralizar(nota)[:MAX_CUERPO], datos["commit"][:8], marca)})
    return plan


def planificar_respuestas(datos, hilos, usuario):
    """Decide en qué hilos se responde y cuáles se reabren. No toca la red.

    Solo los hilos de una revisión hecha con esta cuenta, una vez por commit y
    hasta MAX_RESPUESTAS_POR_HILO veces: después decide la persona.
    """
    plan = []
    por_marca = {h["marca"]: h for h in hilos}
    vistas = set()
    for r in datos.get("respuestas", []):
        hilo = por_marca.get(r["hilo"])
        titulo = {"titulo": (hilo or {}).get("titulo") or r["hilo"]}

        def omitir(motivo):
            plan.append({"accion": "omitir", "motivo": motivo, "hallazgo": titulo})

        if hilo is None:
            omitir("no existe un hilo con esa marca")
        elif r["hilo"] in vistas:
            omitir("respuesta repetida en la misma tanda")
        elif not usuario or hilo.get("autor") != usuario:
            omitir("el hilo no es de esta cuenta")
        elif datos["commit"][:8] in hilo["verificado_en"]:
            omitir("ya respondido para este commit")
        elif len(hilo["verificado_en"]) >= MAX_RESPUESTAS_POR_HILO:
            omitir("tope de %d respuestas en el hilo: decide la persona" % MAX_RESPUESTAS_POR_HILO)
        elif r["resultado"] == "resuelto sin corregir" and not hilo.get("resuelto"):
            omitir("el hilo no está resuelto: sigue pendiente, sin responder")
        else:
            vistas.add(r["hilo"])
            plan.append({"accion": "respuesta", "hilo": hilo, "reabrir": bool(hilo.get("resuelto")),
                         "hallazgo": titulo, "cuerpo": armar_respuesta(r, hilo, datos["commit"])})
    return plan


def describir(plan):
    filas = []
    for p in plan:
        h = p.get("hallazgo", {})
        if p["accion"] == "linea":
            filas.append("EN LÍNEA  %s:%s  %s" % (p["ruta"], p["linea"], h["titulo"]))
        elif p["accion"] == "general":
            lugar = "%s:%s" % (h.get("archivo"), h.get("linea")) if h.get("archivo") else "sin archivo"
            filas.append("GENERAL   (%s no está en el diff)  %s" % (lugar, h["titulo"]))
        elif p["accion"] == "nota":
            filas.append("NOTA      %s" % p["cuerpo"].splitlines()[0])
        elif p["accion"] == "respuesta":
            filas.append("RESPUESTA %s  %s  %s" % ("y reabre" if p["reabrir"] else "sin reabrir",
                                                 p["hilo"].get("url") or "", h["titulo"]))
        else:
            filas.append("OMITIDO   (%s)  %s" % (p["motivo"], h.get("titulo", "")))
    return "\n".join(filas)


# ---------- plataformas ----------

def ejecutar(args, entrada=None):
    r = subprocess.run(args, input=entrada, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("%s: %s" % (" ".join(args[:4]), (r.stderr or r.stdout).strip()[:300]))
    return r.stdout


def json_paginado(texto):
    """`gh --paginate` y `glab --paginate` pegan una lista por página: las une."""
    lector, pos, todo = json.JSONDecoder(), 0, []
    while pos < len(texto):
        while pos < len(texto) and texto[pos].isspace():
            pos += 1
        if pos >= len(texto):
            break
        valor, pos = lector.raw_decode(texto, pos)
        todo.extend(valor if isinstance(valor, list) else [valor])
    return todo


def enviar(cli, metodo, ruta, cuerpo):
    """El texto viaja en un archivo JSON, nunca dentro del comando."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(cuerpo, f, ensure_ascii=False)
    try:
        args = [cli, "api", "-X", metodo, ruta, "--input", f.name]
        if cli == "glab":
            args[2:2] = ["-H", "Content-Type: application/json"]
        return json.loads(ejecutar(args) or "{}")
    finally:
        os.unlink(f.name)


class GitHub:
    nombre = "GitHub"

    def __init__(self, numero):
        self.n = numero
        self.repo = ejecutar(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"]).strip()
        self.base = "repos/%s" % self.repo

    def commit_actual(self):
        return json.loads(ejecutar(["gh", "api", "%s/pulls/%d" % (self.base, self.n)]))["head"]["sha"]

    def archivos(self):
        diff = ejecutar(["gh", "api", "%s/pulls/%d" % (self.base, self.n),
                         "-H", "Accept: application/vnd.github.v3.diff"])
        return archivos_de_diff(diff)

    def textos_publicados(self):
        textos = []
        for ruta in ("pulls/%d/comments", "issues/%d/comments"):
            salida = ejecutar(["gh", "api", "--paginate", "%s/%s" % (self.base, ruta % self.n)])
            textos.extend(c.get("body") or "" for c in json_paginado(salida))
        return textos

    def en_linea(self, p, commit):
        r = enviar("gh", "POST", "%s/pulls/%d/comments" % (self.base, self.n),
                   {"body": p["cuerpo"], "commit_id": commit, "path": p["ruta"],
                    "line": p["linea"], "side": "RIGHT"})
        return r.get("html_url")

    def general(self, cuerpo):
        return enviar("gh", "POST", "%s/issues/%d/comments" % (self.base, self.n), {"body": cuerpo}).get("html_url")

    def usuario(self):
        return json.loads(ejecutar(["gh", "api", "user"])).get("login")

    def responder(self, hilo, cuerpo):
        if hilo.get("en_linea"):
            return enviar("gh", "POST", "%s/pulls/%d/comments/%d/replies"
                          % (self.base, self.n, hilo["comentario_id"]), {"body": cuerpo}).get("html_url")
        # Un comentario general de GitHub no tiene hilo: la respuesta va aparte y lo enlaza.
        return self.general("%s\n\n<sub>Sobre %s</sub>" % (cuerpo, hilo.get("url") or "un comentario anterior"))

    def reabrir(self, hilo):
        consulta = ("mutation($id: ID!) { unresolveReviewThread(input: {threadId: $id})"
                    " { thread { isResolved } } }")
        ejecutar(["gh", "api", "graphql", "-f", "query=" + consulta, "-f", "id=" + hilo["id"]])



class GitLab:
    nombre = "GitLab"

    def __init__(self, numero):
        self.n = numero
        self.base = "projects/:id/merge_requests/%d" % numero
        self._mr = None

    def mr(self):
        if self._mr is None:
            self._mr = json.loads(ejecutar(["glab", "api", self.base]))
        return self._mr

    def commit_actual(self):
        return self.mr()["sha"]

    def archivos(self):
        salida = ejecutar(["glab", "api", "--paginate", self.base + "/diffs?per_page=100"])
        return {d["new_path"]: lineas_de_trozos(d.get("diff") or "")
                for d in json_paginado(salida) if not d.get("deleted_file")}

    def textos_publicados(self):
        salida = ejecutar(["glab", "api", "--paginate", self.base + "/discussions?per_page=100"])
        return [n.get("body") or "" for d in json_paginado(salida) for n in d.get("notes", [])]

    def _url(self, respuesta):
        notas = respuesta.get("notes") or [respuesta]
        return "%s#note_%s" % (self.mr().get("web_url", ""), notas[0].get("id", ""))

    def en_linea(self, p, commit):
        refs = self.mr()["diff_refs"]
        posicion = {"position_type": "text", "base_sha": refs["base_sha"], "start_sha": refs["start_sha"],
                    "head_sha": refs["head_sha"], "new_path": p["ruta"], "old_path": p["ruta"],
                    "new_line": p["linea"]}
        if p["linea_vieja"] is not None:
            posicion["old_line"] = p["linea_vieja"]
        return self._url(enviar("glab", "POST", self.base + "/discussions",
                                {"body": p["cuerpo"], "position": posicion}))

    def general(self, cuerpo):
        return self._url(enviar("glab", "POST", self.base + "/discussions", {"body": cuerpo}))

    def usuario(self):
        return json.loads(ejecutar(["glab", "api", "user"])).get("username")

    def responder(self, hilo, cuerpo):
        return self._url(enviar("glab", "POST", "%s/discussions/%s/notes" % (self.base, hilo["id"]),
                                {"body": cuerpo}))

    def reabrir(self, hilo):
        enviar("glab", "PUT", "%s/discussions/%s" % (self.base, hilo["id"]), {"resolved": False})



def detectar_plataforma(remoto):
    return "github" if "github.com" in remoto else "gitlab"


def publicar(plan, plataforma, commit):
    resultados = []
    for p in plan:
        if p["accion"] == "omitir":
            continue
        try:
            if p["accion"] == "respuesta":
                url = plataforma.responder(p["hilo"], p["cuerpo"])
                resultado = {"accion": "respuesta", "url": url, "titulo": p["hallazgo"]["titulo"]}
                if p["reabrir"]:
                    try:
                        plataforma.reabrir(p["hilo"])
                        resultado["reabierto"] = True
                    except RuntimeError as error:
                        resultado["sin_reabrir"] = str(error)
                resultados.append(resultado)
                continue
            if p["accion"] == "linea":
                try:
                    url = plataforma.en_linea(p, commit)
                except RuntimeError:
                    p = dict(p, accion="general", cuerpo=armar_cuerpo(p["hallazgo"], False))
                    url = plataforma.general(p["cuerpo"])
            else:
                url = plataforma.general(p["cuerpo"])
            resultados.append({"accion": p["accion"], "url": url,
                               "titulo": p.get("hallazgo", {}).get("titulo", "")})
        except (RuntimeError, TypeError, KeyError) as error:
            resultados.append({"accion": "fallo", "error": str(error),
                               "titulo": p.get("hallazgo", {}).get("titulo", "")})
    return resultados


def main(argv=None):
    ap = argparse.ArgumentParser(description="Publica los hallazgos de una revisión en un PR o MR.")
    ap.add_argument("archivo", help="hallazgos.json")
    ap.add_argument("--aplicar", action="store_true", help="publica; sin esto solo muestra qué haría")
    ap.add_argument("--plataforma", choices=["github", "gitlab"], help="por defecto, según el remoto origin")
    args = ap.parse_args(argv)
    try:
        with open(args.archivo, encoding="utf-8") as f:
            datos = json.load(f)
        validar(datos)
        nombre = args.plataforma or detectar_plataforma(ejecutar(["git", "remote", "get-url", "origin"]))
        plataforma = (GitHub if nombre == "github" else GitLab)(datos["pr"])
        actual = plataforma.commit_actual()
        if not actual.startswith(datos["commit"]):
            print("DETENIDO: el %s cambió desde la revisión (revisado %s, ahora %s). Revisa de nuevo."
                  % ("PR" if nombre == "github" else "MR", datos["commit"][:8], actual[:8]))
            return 2
        plan = planificar(datos, plataforma.archivos(), marcas_en(plataforma.textos_publicados()))
        if datos.get("respuestas"):
            # Aquí y no arriba: hilos.py importa este módulo.
            import hilos
            leer = hilos.leer_github if nombre == "github" else hilos.leer_gitlab
            plan += planificar_respuestas(dict(datos, commit=actual), leer(datos["pr"])[1], plataforma.usuario())
    except (ErrorDeUso, RuntimeError, OSError, ValueError, KeyError) as error:
        print("ERROR: %s" % error, file=sys.stderr)
        return 1
    print(describir(plan) or "Nada que publicar.")
    if not args.aplicar:
        print("\nNo se publicó nada. Repite con --aplicar para publicar.")
        return 0
    resultados = publicar(plan, plataforma, actual)
    print()
    for r in resultados:
        if r["accion"] == "fallo":
            print("FALLÓ     %s — %s" % (r["titulo"], r["error"]))
        elif r.get("sin_reabrir"):
            print("RESPONDIDO SIN REABRIR %s %s — %s" % (r["url"] or "", r["titulo"], r["sin_reabrir"]))
        elif r.get("reabierto"):
            print("RESPONDIDO Y REABIERTO %s %s" % (r["url"] or "", r["titulo"]))
        else:
            print("PUBLICADO %s %s" % (r["url"] or "", r["titulo"]))
    return 3 if any(r["accion"] == "fallo" or r.get("sin_reabrir") for r in resultados) else 0


if __name__ == "__main__":
    sys.exit(main())
