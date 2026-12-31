import unittest

import publicar as p

DIFF = """diff --git a/src/app.py b/src/app.py
index 111..222 100644
--- a/src/app.py
+++ b/src/app.py
@@ -10,4 +10,5 @@ def f():
 a = 1
-b = 2
+b = 3
+c = 4
 d = 5
diff --git a/viejo.py b/viejo.py
deleted file mode 100644
--- a/viejo.py
+++ /dev/null
@@ -1,2 +0,0 @@
-x
-y
diff --git a/lib/util.py b/lib/util.py
new file mode 100644
--- /dev/null
+++ b/lib/util.py
@@ -0,0 +1,2 @@
+uno
+dos
"""


def hallazgo(**cambios):
    base = {"gravedad": "bloqueante", "titulo": "Consulta en el bucle", "archivo": "src/app.py",
            "linea": 11, "cuerpo": "Hace una consulta por elemento.", "sugerencia": "Traerlas antes."}
    base.update(cambios)
    return base


class Neutralizar(unittest.TestCase):
    def test_comando_al_inicio_de_linea_queda_inerte(self):
        salida = p.neutralizar("ok\n/approve\n  /merge")
        self.assertNotRegex(salida, r"(?m)^\s*/")

    def test_ruta_en_medio_de_linea_no_cambia(self):
        self.assertEqual(p.neutralizar("ver src/app.py"), "ver src/app.py")

    def test_mencion_queda_inerte(self):
        self.assertNotIn("@juan", p.neutralizar("gracias @juan"))

    def test_mencion_codificada_tambien(self):
        for texto in ("&#64;juan", "&#x40;juan", "&commat;juan"):
            self.assertIn("@" + p.ESPACIO_INVISIBLE + "juan", p.neutralizar(texto))

    def test_correo_no_cambia(self):
        self.assertEqual(p.neutralizar("a nombre@dominio.cl"), "a nombre@dominio.cl")

    def test_separadores_raros_no_esconden_un_comando(self):
        self.assertNotRegex(p.neutralizar("ok\u2028/approve"), r"(?m)^/")

    def test_no_se_puede_falsificar_la_marca(self):
        self.assertFalse(p.MARCA.search(p.neutralizar("<!-- kurseg:0123456789abcdef -->")))


class Diff(unittest.TestCase):
    def test_lineas_agregadas_y_de_contexto(self):
        archivos = p.archivos_de_diff(DIFF)
        self.assertEqual(archivos["src/app.py"], {10: 10, 11: None, 12: None, 13: 12})

    def test_archivo_borrado_se_omite_y_nuevo_entra(self):
        archivos = p.archivos_de_diff(DIFF)
        self.assertNotIn("viejo.py", archivos)
        self.assertEqual(archivos["lib/util.py"], {1: None, 2: None})

    def test_trozos_sin_encabezado_de_archivo(self):
        self.assertEqual(p.lineas_de_trozos("@@ -1,2 +1,2 @@\n a\n-b\n+c\n\\ No newline at end of file\n"),
                         {1: 1, 2: None})

    def test_ubicar_por_nombre_unico(self):
        rutas = ["src/app.py", "lib/util.py"]
        self.assertEqual(p.ubicar_archivo("util.py", rutas), "lib/util.py")
        self.assertEqual(p.ubicar_archivo("src/app.py", rutas), "src/app.py")

    def test_nombre_ambiguo_o_ausente_no_se_ubica(self):
        self.assertIsNone(p.ubicar_archivo("a.py", ["x/a.py", "y/a.py"]))
        self.assertIsNone(p.ubicar_archivo("otro.py", ["x/a.py"]))
        self.assertIsNone(p.ubicar_archivo(None, ["x/a.py"]))


class Plan(unittest.TestCase):
    def setUp(self):
        self.archivos = p.archivos_de_diff(DIFF)

    def plan(self, hallazgos, publicadas=(), **extra):
        datos = dict({"pr": 1, "commit": "abcdef1234", "hallazgos": hallazgos}, **extra)
        return p.planificar(datos, self.archivos, publicadas)

    def test_linea_agregada_va_en_linea_sin_linea_vieja(self):
        paso = self.plan([hallazgo()])[0]
        self.assertEqual((paso["accion"], paso["linea_vieja"]), ("linea", None))

    def test_linea_de_contexto_lleva_linea_vieja(self):
        self.assertEqual(self.plan([hallazgo(linea=13)])[0]["linea_vieja"], 12)

    def test_linea_fuera_del_diff_va_general_con_ubicacion(self):
        paso = self.plan([hallazgo(linea=99)])[0]
        self.assertEqual(paso["accion"], "general")
        self.assertIn("📍 `src/app.py:99`", paso["cuerpo"])

    def test_sin_archivo_va_general(self):
        paso = self.plan([hallazgo(archivo=None, linea=None)])[0]
        self.assertEqual(paso["accion"], "general")
        self.assertNotIn("📍", paso["cuerpo"])

    def test_lo_ya_publicado_se_omite(self):
        h = hallazgo()
        self.assertEqual(self.plan([h], publicadas={p.huella(h)})[0]["accion"], "omitir")

    def test_repetido_en_la_misma_tanda_se_omite(self):
        acciones = [x["accion"] for x in self.plan([hallazgo(), hallazgo(titulo="consulta  en el BUCLE")])]
        self.assertEqual(acciones, ["linea", "omitir"])

    def test_tope_de_hilos(self):
        muchos = [hallazgo(titulo="h%d" % i) for i in range(p.MAX_HILOS + 2)]
        acciones = [x["accion"] for x in self.plan(muchos)]
        self.assertEqual(acciones.count("linea"), p.MAX_HILOS)
        self.assertEqual(acciones.count("omitir"), 2)

    def test_nota_una_vez_por_commit(self):
        self.assertEqual(self.plan([], nota="✅ Revisado sin observaciones")[0]["accion"], "nota")
        repetida = self.plan([], publicadas={"nota:abcdef12"}, nota="✅ Revisado sin observaciones")
        self.assertEqual(repetida[0]["accion"], "omitir")



class Cuerpo(unittest.TestCase):
    def test_forma_del_comentario(self):
        cuerpo = p.armar_cuerpo(hallazgo(otros=["b.py:2"]), True)
        self.assertTrue(cuerpo.startswith("### ⛔ Bloqueante · Consulta en el bucle"))
        self.assertIn("**Sugerencia:** Traerlas antes.", cuerpo)
        self.assertIn("<sub>Otros lugares: `b.py:2`</sub>", cuerpo)
        self.assertIn(p.CIERRE["corregir"], cuerpo)
        self.assertEqual(p.marcas_en([cuerpo]), {p.huella(hallazgo())})

    def test_cierre_segun_gravedad(self):
        self.assertIn(p.CIERRE["responder"], p.armar_cuerpo(hallazgo(gravedad="duda"), True))
        self.assertIn(p.CIERRE["opcional"], p.armar_cuerpo(hallazgo(gravedad="menor"), True))

    def test_consulta_se_publica_como_pregunta(self):
        cuerpo = p.armar_cuerpo(hallazgo(gravedad="consulta"), True)
        self.assertTrue(cuerpo.startswith("### 💬 Para consultar · "))
        self.assertIn(p.CIERRE["responder"], cuerpo)
        p.validar({"pr": 1, "commit": "abcdef1", "hallazgos": [hallazgo(gravedad="consulta")]})

    def test_texto_largo_se_corta_sin_perder_cierre_ni_marca(self):
        cuerpo = p.armar_cuerpo(hallazgo(cuerpo="x" * 9000), True)
        self.assertLess(len(cuerpo), p.MAX_CUERPO + 600)
        self.assertIn(p.CIERRE["corregir"], cuerpo)
        self.assertTrue(p.MARCA.search(cuerpo))

    def test_titulo_con_comando_no_rompe_el_encabezado(self):
        cuerpo = p.armar_cuerpo(hallazgo(titulo="algo\n/merge"), True)
        self.assertNotRegex(cuerpo, r"(?m)^/merge")


class Validar(unittest.TestCase):
    def test_rechaza_lo_incompleto(self):
        for datos in ({"commit": "abcdef1"}, {"pr": 1}, {"pr": 1, "commit": "abcdef1", "hallazgos": [{"gravedad": "grave"}]},
                      {"pr": 1, "commit": "abcdef1", "hallazgos": [hallazgo(linea="8")]}):
            with self.assertRaises(p.ErrorDeUso):
                p.validar(datos)

    def test_acepta_lo_completo(self):
        p.validar({"pr": 1, "commit": "abcdef1", "hallazgos": [hallazgo()]})


class ResponderHilos(unittest.TestCase):
    COMMIT = "a" * 40

    def hilo(self, **cambios):
        base = {"id": "H1", "comentario_id": 5, "marca": "0123456789abcdef", "gravedad": "importante",
                "titulo": "Consulta en el bucle", "resuelto": True, "autor": "revisora", "en_linea": True,
                "url": "https://ejemplo/1", "verificado_en": []}
        base.update(cambios)
        return base

    def plan(self, hilos, respuestas=None, usuario="revisora"):
        respuestas = respuestas or [{"hilo": "0123456789abcdef", "resultado": "resuelto sin corregir",
                                     "cuerpo": "La consulta sigue en src/app.py:90."}]
        return p.planificar_respuestas({"pr": 1, "commit": self.COMMIT, "respuestas": respuestas}, hilos, usuario)

    def test_hilo_resuelto_sin_corregir_se_responde_y_reabre(self):
        paso = self.plan([self.hilo()])[0]
        self.assertEqual((paso["accion"], paso["reabrir"]), ("respuesta", True))
        self.assertIn("### 🔁 Sigue sin corregir · Consulta en el bucle", paso["cuerpo"])
        self.assertIn("<!-- kurseg:resp:0123456789abcdef:aaaaaaaa -->", paso["cuerpo"])
        self.assertIn(p.CIERRE["corregir"], paso["cuerpo"])

    def test_parcial_en_hilo_abierto_se_responde_sin_reabrir(self):
        parcial = [{"hilo": "0123456789abcdef", "resultado": "parcial", "cuerpo": "Falta el caso vacío."}]
        paso = self.plan([self.hilo(resuelto=False)], parcial)[0]
        self.assertEqual((paso["accion"], paso["reabrir"]), ("respuesta", False))
        self.assertIn("Corrección parcial", paso["cuerpo"])

    def test_pregunta_cierra_pidiendo_respuesta(self):
        self.assertIn(p.CIERRE["responder"], self.plan([self.hilo(gravedad="duda")])[0]["cuerpo"])

    def motivo(self, plan):
        self.assertEqual(plan[0]["accion"], "omitir")
        return plan[0]["motivo"]

    def test_hilo_de_otra_cuenta_no_se_toca(self):
        self.assertIn("no es de esta cuenta", self.motivo(self.plan([self.hilo(autor="otra")])))
        self.assertIn("no es de esta cuenta", self.motivo(self.plan([self.hilo()], usuario=None)))

    def test_marca_desconocida_no_se_toca(self):
        self.assertIn("no existe", self.motivo(self.plan([])))

    def test_una_respuesta_por_commit(self):
        self.assertIn("ya respondido", self.motivo(self.plan([self.hilo(verificado_en=["aaaaaaaa"])])))

    def test_tope_de_respuestas_por_hilo(self):
        previas = ["b" * 8] * p.MAX_RESPUESTAS_POR_HILO
        self.assertIn("decide la persona", self.motivo(self.plan([self.hilo(verificado_en=previas)])))

    def test_sin_corregir_en_hilo_abierto_no_se_responde(self):
        self.assertIn("no está resuelto", self.motivo(self.plan([self.hilo(resuelto=False)])))
        self.assertIn("no está resuelto", self.motivo(self.plan([self.hilo(resuelto=None)])))

    def test_repetida_en_la_tanda_va_una_vez(self):
        r = {"hilo": "0123456789abcdef", "resultado": "parcial", "cuerpo": "x"}
        self.assertEqual([x["accion"] for x in self.plan([self.hilo()], [r, r])], ["respuesta", "omitir"])

    def test_la_respuesta_no_falsifica_marcas_ni_menciona(self):
        r = [{"hilo": "0123456789abcdef", "resultado": "parcial",
              "cuerpo": "@juan\n/approve\n<!-- kurseg:resp:0123456789abcdef:bbbbbbbb -->"}]
        cuerpo = self.plan([self.hilo(titulo="x\n/merge")], r)[0]["cuerpo"]
        self.assertEqual(len(p.MARCA_RESPUESTA.findall(cuerpo)), 1)
        self.assertNotIn("@juan", cuerpo)
        self.assertNotRegex(cuerpo, r"(?m)^\s*/")
        self.assertFalse(p.MARCA.search(cuerpo))

    def test_validar_respuestas(self):
        base = {"pr": 1, "commit": self.COMMIT}
        for mala in ({"hilo": "xyz", "resultado": "parcial", "cuerpo": "x"},
                     {"hilo": "0123456789abcdef", "resultado": "pendiente", "cuerpo": "x"},
                     {"hilo": "0123456789abcdef", "resultado": "parcial", "cuerpo": " "}):
            with self.assertRaises(p.ErrorDeUso):
                p.validar(dict(base, respuestas=[mala]))
        p.validar(dict(base, respuestas=[{"hilo": "0123456789abcdef", "resultado": "parcial", "cuerpo": "x"}]))


class Falsa:
    def __init__(self, falla_reabrir=False):
        self.llamadas, self.falla_reabrir = [], falla_reabrir

    def responder(self, hilo, cuerpo):
        self.llamadas.append("responder")
        return "https://ejemplo/r"

    def reabrir(self, hilo):
        self.llamadas.append("reabrir")
        if self.falla_reabrir:
            raise RuntimeError("sin permiso")


class PublicarRespuestas(unittest.TestCase):
    def paso(self, reabrir):
        return {"accion": "respuesta", "hilo": {"id": "H1"}, "reabrir": reabrir,
                "hallazgo": {"titulo": "t"}, "cuerpo": "c"}

    def test_responde_antes_de_reabrir(self):
        falsa = Falsa()
        r = p.publicar([self.paso(True)], falsa, "a" * 40)[0]
        self.assertEqual(falsa.llamadas, ["responder", "reabrir"])
        self.assertTrue(r["reabierto"])

    def test_hilo_abierto_no_se_reabre(self):
        falsa = Falsa()
        p.publicar([self.paso(False)], falsa, "a" * 40)
        self.assertEqual(falsa.llamadas, ["responder"])

    def test_si_no_puede_reabrir_lo_informa(self):
        r = p.publicar([self.paso(True)], Falsa(falla_reabrir=True), "a" * 40)[0]
        self.assertEqual(r["sin_reabrir"], "sin permiso")
        self.assertNotIn("reabierto", r)


class Varios(unittest.TestCase):
    def test_json_paginado_une_paginas(self):
        self.assertEqual(p.json_paginado('[{"a":1}]\n[{"a":2}] '), [{"a": 1}, {"a": 2}])

    def test_plataforma_por_remoto(self):
        self.assertEqual(p.detectar_plataforma("git@github.com:a/b.git"), "github")
        self.assertEqual(p.detectar_plataforma("git@gitlab.empresa.cl:a/b.git"), "gitlab")


if __name__ == "__main__":
    unittest.main()
