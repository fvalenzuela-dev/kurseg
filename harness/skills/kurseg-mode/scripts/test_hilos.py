import unittest

import hilos as h
import publicar as p


def publicado(en_linea=True, **cambios):
    hallazgo = {"gravedad": "importante", "titulo": "Consulta en el bucle", "archivo": "src/app.py",
                "linea": 11, "cuerpo": "Hace una consulta por elemento.", "sugerencia": "Traerlas antes."}
    hallazgo.update(cambios)
    return p.armar_cuerpo(hallazgo, en_linea)


class LeerComentario(unittest.TestCase):
    def test_recupera_lo_que_publico_el_script(self):
        leido = h.leer_comentario(publicado())
        self.assertEqual(leido["gravedad"], "importante")
        self.assertEqual(leido["titulo"], "Consulta en el bucle")
        self.assertRegex(leido["marca"], r"^[0-9a-f]{16}$")
        self.assertIn("Hace una consulta por elemento.", leido["cuerpo"])
        self.assertIn("Traerlas antes.", leido["cuerpo"])

    def test_el_texto_no_trae_el_cierre_ni_la_marca(self):
        leido = h.leer_comentario(publicado())
        self.assertNotIn("resuelve este hilo", leido["cuerpo"])
        self.assertNotIn("kurseg:", leido["cuerpo"])

    def test_cada_gravedad_se_reconoce_por_su_nombre(self):
        for gravedad in p.GRAVEDADES:
            self.assertEqual(h.leer_comentario(publicado(gravedad=gravedad))["gravedad"], gravedad)

    def test_comentario_general_trae_su_lugar(self):
        leido = h.leer_comentario(publicado(en_linea=False))
        self.assertEqual((leido["archivo"], leido["linea"]), ("src/app.py", 11))
        self.assertNotIn("📍", leido["cuerpo"])

    def test_sin_marca_o_con_la_de_la_nota_no_es_un_hilo(self):
        self.assertIsNone(h.leer_comentario("Un comentario de otra persona"))
        self.assertIsNone(h.leer_comentario(None))
        self.assertIsNone(h.leer_comentario("✅ Revisado sin observaciones\n\n<!-- kurseg:nota:0123abcd -->"))


class GitHub(unittest.TestCase):
    def nodo(self, respuestas=(), **cambios):
        comentarios = [{"author": {"login": "revisora"}, "body": publicado(), "createdAt": "2026-01-01",
                        "url": "https://ejemplo/1", "originalCommit": {"oid": "abc123"}}]
        comentarios += [{"author": {"login": "autor"}, "body": r, "createdAt": "2026-01-02"} for r in respuestas]
        nodo = {"isResolved": False, "path": "src/app.py", "line": 14, "originalLine": 11,
                "comments": {"nodes": comentarios}}
        nodo.update(cambios)
        return nodo

    def test_hilo_en_linea(self):
        hilo = h.hilos_de_github([self.nodo(["Listo"], isResolved=True)], [])[0]
        self.assertTrue(hilo["resuelto"])
        self.assertTrue(hilo["en_linea"])
        self.assertEqual((hilo["archivo"], hilo["linea"], hilo["commit"]), ("src/app.py", 14, "abc123"))
        self.assertEqual(hilo["autor"], "revisora")
        self.assertEqual(hilo["respuestas"], [{"autor": "autor", "fecha": "2026-01-02", "cuerpo": "Listo"}])

    def test_linea_que_ya_no_esta_en_el_diff_usa_la_original(self):
        self.assertEqual(h.hilos_de_github([self.nodo(line=None)], [])[0]["linea"], 11)

    def test_hilos_ajenos_se_omiten(self):
        ajeno = {"isResolved": False, "path": "a.py", "line": 1,
                 "comments": {"nodes": [{"author": {"login": "x"}, "body": "¿Y esto?"}]}}
        self.assertEqual(h.hilos_de_github([ajeno, {"comments": {"nodes": []}}], []), [])

    def test_comentario_general_no_tiene_estado_ni_commit(self):
        general = {"user": {"login": "revisora"}, "body": publicado(en_linea=False), "html_url": "https://ejemplo/2"}
        hilo = h.hilos_de_github([], [general, {"body": "otro"}])[0]
        self.assertIsNone(hilo["resuelto"])
        self.assertIsNone(hilo["commit"])
        self.assertFalse(hilo["en_linea"])
        self.assertEqual((hilo["archivo"], hilo["linea"]), ("src/app.py", 11))

    def test_autor_borrado_no_rompe(self):
        nodo = self.nodo()
        nodo["comments"]["nodes"][0]["author"] = None
        self.assertIsNone(h.hilos_de_github([nodo], [])[0]["autor"])


class GitLab(unittest.TestCase):
    def discusion(self, en_linea=True, respuestas=(), **cambios):
        primera = {"id": 7, "author": {"username": "revisora"}, "body": publicado(en_linea),
                   "created_at": "2026-01-01", "resolvable": True, "resolved": False}
        if en_linea:
            primera["position"] = {"new_path": "src/app.py", "new_line": 11, "head_sha": "abc123"}
        primera.update(cambios)
        return {"notes": [primera] + list(respuestas)}

    def test_hilo_en_linea(self):
        respuesta = {"author": {"username": "autor"}, "body": "Listo", "created_at": "2026-01-02"}
        sistema = {"system": True, "body": "resolved all threads"}
        hilo = h.hilos_de_gitlab([self.discusion(respuestas=[sistema, respuesta], resolved=True)], "https://gl/mr/1")[0]
        self.assertTrue(hilo["resuelto"])
        self.assertEqual((hilo["archivo"], hilo["linea"], hilo["commit"]), ("src/app.py", 11, "abc123"))
        self.assertEqual(hilo["url"], "https://gl/mr/1#note_7")
        self.assertEqual([r["cuerpo"] for r in hilo["respuestas"]], ["Listo"])

    def test_hilo_general_toma_el_lugar_del_texto(self):
        hilo = h.hilos_de_gitlab([self.discusion(en_linea=False)], "")[0]
        self.assertFalse(hilo["en_linea"])
        self.assertIsNone(hilo["commit"])
        self.assertFalse(hilo["resuelto"])
        self.assertEqual((hilo["archivo"], hilo["linea"]), ("src/app.py", 11))

    def test_nota_que_no_se_puede_resolver_queda_sin_estado(self):
        self.assertIsNone(h.hilos_de_gitlab([self.discusion(resolvable=False)], "")[0]["resuelto"])

    def test_discusiones_ajenas_se_omiten(self):
        ajena = {"notes": [{"id": 1, "body": "¿Y esto?", "author": {"username": "x"}}]}
        self.assertEqual(h.hilos_de_gitlab([ajena, {"notes": [{"system": True, "body": "x"}]}], ""), [])


class Verificaciones(unittest.TestCase):
    def respuesta(self, marca, commit):
        hilo = {"marca": marca, "titulo": "t", "gravedad": "importante"}
        return p.armar_respuesta({"resultado": "parcial", "cuerpo": "Falta el caso vacío."}, hilo, commit)

    def test_cuenta_solo_las_respuestas_de_su_hilo(self):
        marca = h.leer_comentario(publicado())["marca"]
        textos = [self.respuesta(marca, "a" * 40), "Listo", self.respuesta("f" * 16, "b" * 40), None]
        self.assertEqual(h.verificaciones(marca, textos), ["a" * 8])

    def test_github_en_linea_trae_ids_y_verificaciones(self):
        marca = h.leer_comentario(publicado())["marca"]
        nodo = {"id": "PRRT_1", "isResolved": True, "path": "src/app.py", "line": 11, "comments": {"nodes": [
            {"databaseId": 55, "author": {"login": "revisora"}, "body": publicado()},
            {"author": {"login": "revisora"}, "body": self.respuesta(marca, "c" * 40)}]}}
        hilo = h.hilos_de_github([nodo], [])[0]
        self.assertEqual((hilo["id"], hilo["comentario_id"], hilo["verificado_en"]), ("PRRT_1", 55, ["c" * 8]))

    def test_github_general_busca_su_respuesta_entre_los_generales(self):
        cuerpo = publicado(en_linea=False)
        marca = h.leer_comentario(cuerpo)["marca"]
        generales = [{"id": 9, "user": {"login": "revisora"}, "body": cuerpo},
                     {"id": 10, "user": {"login": "revisora"}, "body": self.respuesta(marca, "d" * 40)}]
        hilos = h.hilos_de_github([], generales)
        self.assertEqual(len(hilos), 1)
        self.assertEqual((hilos[0]["comentario_id"], hilos[0]["verificado_en"]), (9, ["d" * 8]))

    def test_gitlab_trae_el_id_de_la_discusion(self):
        marca = h.leer_comentario(publicado())["marca"]
        d = {"id": "abc", "notes": [
            {"id": 7, "author": {"username": "revisora"}, "body": publicado(), "resolvable": True, "resolved": True},
            {"id": 8, "author": {"username": "revisora"}, "body": self.respuesta(marca, "e" * 40)}]}
        hilo = h.hilos_de_gitlab([d], "")[0]
        self.assertEqual((hilo["id"], hilo["verificado_en"]), ("abc", ["e" * 8]))


class Respuestas(unittest.TestCase):
    def test_hilo_largo_conserva_las_mas_recientes(self):
        todas = [{"autor": "a", "fecha": str(i), "cuerpo": "r%d" % i} for i in range(h.MAX_RESPUESTAS + 3)]
        salida = h.armar_respuestas(todas)
        self.assertEqual(len(salida["respuestas"]), h.MAX_RESPUESTAS)
        self.assertEqual(salida["respuestas"][-1]["cuerpo"], "r%d" % (h.MAX_RESPUESTAS + 2))
        self.assertEqual(salida["respuestas_omitidas"], 3)

    def test_respuesta_larga_se_corta(self):
        salida = h.armar_respuestas([{"autor": "a", "fecha": "1", "cuerpo": "x" * (h.MAX_TEXTO + 50)}])
        self.assertEqual(len(salida["respuestas"][0]["cuerpo"]), h.MAX_TEXTO + 1)


if __name__ == "__main__":
    unittest.main()
