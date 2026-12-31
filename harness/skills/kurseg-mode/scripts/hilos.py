#!/usr/bin/env python3
"""Lista los hilos que una revisión anterior dejó en un PR (GitHub) o MR (GitLab).

Solo lee. Entrega, por cada comentario publicado con `publicar.py`, su gravedad,
dónde quedó, sobre qué commit se escribió, si el hilo está resuelto, qué le
respondieron y en qué commits ya se le respondió al verificar. Con eso se
verifica si el autor corrigió.

    hilos.py 123        imprime un JSON con `commit` (el actual del PR) y `hilos`

Funciona con Python 3.9 y sin dependencias. Usa `gh` o `glab` ya autenticados.
"""
import argparse
import json
import re
import sys

import publicar as p

MAX_RESPUESTAS = 10
MAX_TEXTO = 2000
ENCABEZADO = re.compile(r"(?m)^### \S+ (.+?) · (.*)$")
LUGAR = re.compile(r"(?m)^📍 `([^`:]+)(?::(\d+))?`")
GRAVEDAD_POR_NOMBRE = {nombre: clave for clave, (_, nombre) in p.GRAVEDADES.items()}

CONSULTA_GITHUB = """
query($dueno: String!, $nombre: String!, $n: Int!, $cursor: String) {
  repository(owner: $dueno, name: $nombre) {
    pullRequest(number: $n) {
      reviewThreads(first: 100, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isResolved
          path
          line
          originalLine
          comments(first: 100) {
            nodes { databaseId author { login } body createdAt url originalCommit { oid } }
          }
        }
      }
    }
  }
}
"""


def recortar(texto):
    texto = str(texto or "").strip()
    return texto if len(texto) <= MAX_TEXTO else texto[:MAX_TEXTO].rstrip() + "…"


def leer_comentario(cuerpo):
    """De un comentario publicado por `publicar.py`: marca, gravedad, título, lugar y texto.

    Devuelve None si no lleva la marca de un hallazgo (otro comentario, o la nota).
    """
    marca = p.MARCA.search(cuerpo or "")
    if not marca or marca.group(1).startswith("nota:"):
        return None
    encabezado = ENCABEZADO.search(cuerpo)
    lugar = LUGAR.search(cuerpo)
    texto = cuerpo[encabezado.end():marca.start()] if encabezado else cuerpo[:marca.start()]
    if lugar:
        texto = texto.replace(lugar.group(0), "")
    for cierre in p.CIERRE.values():
        texto = texto.replace(cierre, "")
    return {
        "marca": marca.group(1),
        "gravedad": GRAVEDAD_POR_NOMBRE.get(encabezado.group(1).strip()) if encabezado else None,
        "titulo": encabezado.group(2).strip() if encabezado else "",
        "archivo": lugar.group(1) if lugar else None,
        "linea": int(lugar.group(2)) if lugar and lugar.group(2) else None,
        "cuerpo": recortar(texto),
    }


def armar_respuestas(respuestas):
    """Deja las más recientes: en un hilo largo, la última respuesta es la que importa."""
    recientes = respuestas[-MAX_RESPUESTAS:]
    return {
        "respuestas": [{"autor": r["autor"], "fecha": r["fecha"], "cuerpo": recortar(r["cuerpo"])}
                       for r in recientes],
        "respuestas_omitidas": len(respuestas) - len(recientes),
    }


def verificaciones(marca, textos):
    """Commits (8 caracteres) en que `publicar.py` ya respondió a este hilo, en orden."""
    return [m.group(2) for texto in textos for m in p.MARCA_RESPUESTA.finditer(texto or "")
            if m.group(1) == marca]


def armar_hilo(leido, autor, url, commit, resuelto, respuestas, archivo=None, linea=None,
               id_hilo=None, id_comentario=None, textos=None):
    hilo = {
        "id": id_hilo,
        "comentario_id": id_comentario,
        "marca": leido["marca"],
        "gravedad": leido["gravedad"],
        "titulo": leido["titulo"],
        "archivo": archivo or leido["archivo"],
        "linea": linea if archivo else leido["linea"],
        "en_linea": bool(archivo),
        "commit": commit,
        "resuelto": resuelto,
        "autor": autor,
        "url": url,
        "cuerpo": leido["cuerpo"],
        "verificado_en": verificaciones(leido["marca"], textos if textos is not None
                                        else [r["cuerpo"] for r in respuestas]),
    }
    hilo.update(armar_respuestas(respuestas))
    return hilo


def hilos_de_github(nodos, generales):
    """`nodos`: reviewThreads de GraphQL. `generales`: comentarios del PR por REST."""
    hilos = []
    for nodo in nodos:
        comentarios = (nodo.get("comments") or {}).get("nodes") or []
        if not comentarios:
            continue
        primero = comentarios[0]
        leido = leer_comentario(primero.get("body"))
        if not leido:
            continue
        respuestas = [{"autor": (c.get("author") or {}).get("login"), "fecha": c.get("createdAt"),
                       "cuerpo": c.get("body")} for c in comentarios[1:]]
        hilos.append(armar_hilo(
            leido, (primero.get("author") or {}).get("login"), primero.get("url"),
            (primero.get("originalCommit") or {}).get("oid"), bool(nodo.get("isResolved")),
            respuestas, nodo.get("path"), nodo.get("line") or nodo.get("originalLine"),
            id_hilo=nodo.get("id"), id_comentario=primero.get("databaseId")))
    cuerpos_generales = [c.get("body") for c in generales]
    for c in generales:
        leido = leer_comentario(c.get("body"))
        if leido:
            # Un comentario general de GitHub no se resuelve ni guarda su commit ni sus respuestas:
            # lo que se le respondió está entre los demás comentarios generales.
            hilos.append(armar_hilo(leido, (c.get("user") or {}).get("login"), c.get("html_url"),
                                    None, None, [], id_comentario=c.get("id"), textos=cuerpos_generales))
    return hilos


def hilos_de_gitlab(discusiones, url_mr):
    hilos = []
    for d in discusiones:
        notas = [n for n in d.get("notes", []) if not n.get("system")]
        if not notas:
            continue
        primera = notas[0]
        leido = leer_comentario(primera.get("body"))
        if not leido:
            continue
        posicion = primera.get("position") or {}
        respuestas = [{"autor": (n.get("author") or {}).get("username"), "fecha": n.get("created_at"),
                       "cuerpo": n.get("body")} for n in notas[1:]]
        hilos.append(armar_hilo(
            leido, (primera.get("author") or {}).get("username"),
            "%s#note_%s" % (url_mr, primera.get("id", "")), posicion.get("head_sha"),
            bool(primera.get("resolved")) if primera.get("resolvable") else None,
            respuestas, posicion.get("new_path"), posicion.get("new_line"),
            id_hilo=d.get("id"), id_comentario=primera.get("id")))
    return hilos


def leer_github(numero):
    plataforma = p.GitHub(numero)
    dueno, nombre = plataforma.repo.split("/", 1)
    nodos, cursor = [], None
    while True:
        args = ["gh", "api", "graphql", "-f", "query=" + CONSULTA_GITHUB, "-f", "dueno=" + dueno,
                "-f", "nombre=" + nombre, "-F", "n=%d" % numero]
        if cursor:
            args += ["-f", "cursor=" + cursor]
        pagina = json.loads(p.ejecutar(args))["data"]["repository"]["pullRequest"]["reviewThreads"]
        nodos.extend(pagina["nodes"])
        if not pagina["pageInfo"]["hasNextPage"]:
            break
        cursor = pagina["pageInfo"]["endCursor"]
    generales = p.json_paginado(p.ejecutar(
        ["gh", "api", "--paginate", "%s/issues/%d/comments" % (plataforma.base, numero)]))
    return plataforma.commit_actual(), hilos_de_github(nodos, generales)


def leer_gitlab(numero):
    plataforma = p.GitLab(numero)
    discusiones = p.json_paginado(p.ejecutar(
        ["glab", "api", "--paginate", plataforma.base + "/discussions?per_page=100"]))
    return plataforma.commit_actual(), hilos_de_gitlab(discusiones, plataforma.mr().get("web_url", ""))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lista los hilos de una revisión anterior en un PR o MR.")
    ap.add_argument("pr", type=int, help="número del PR o MR")
    ap.add_argument("--plataforma", choices=["github", "gitlab"], help="por defecto, según el remoto origin")
    args = ap.parse_args(argv)
    try:
        nombre = args.plataforma or p.detectar_plataforma(p.ejecutar(["git", "remote", "get-url", "origin"]))
        commit, hilos = (leer_github if nombre == "github" else leer_gitlab)(args.pr)
    except (RuntimeError, OSError, ValueError, KeyError, TypeError) as error:
        print("ERROR: %s" % error, file=sys.stderr)
        return 1
    print(json.dumps({"pr": args.pr, "commit": commit, "hilos": hilos}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
