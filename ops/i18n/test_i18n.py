"""Pruebas del generador y del chequeo sin Spanglish (2-dic-2026). Correr con: python3 -m unittest ops/i18n/test_i18n.py"""
import json, shutil, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import i18n

PAG = ["index.html"]
ZONAS = ('<header class="hero"><h1>Hola mundo</h1></header><section id="apollo"><p>Apollo es otro</p></section>'
         '<section class="partners" id="partners"><p>Nuestros aliados</p></section><div class="banner-marca"><p>Tu plataforma</p></div></section>'
         '<section id="precio"><p>Precio fijo</p></section>')
PAGINA = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Inntuitivo — Tu agente de ventas</title>
<meta name="description" content="Un agente que busca clientes para ti.">
<link rel="alternate" hreflang="es" href="https://www.inntuitivo.com/"><link rel="alternate" hreflang="en" href="https://www.inntuitivo.com/en/">
<link rel="alternate" hreflang="x-default" href="https://www.inntuitivo.com/"><link rel="canonical" href="https://www.inntuitivo.com/"><script src="/idioma.js"></script></head>
<body><nav><a class="idioma-sel" data-idioma="en" href="/en/" hreflang="en" lang="en" translate="no" aria-label="English" title="English">EN</a></nav>
%s<p>Escribe tu sitio y <a href="/terminos.html">lee los términos</a>.</p><img src="logo.png" alt="Logo de la empresa">
<script>var m = T("No pudimos guardar tu firma."); var c = 'btn btn-primario';</script></body></html>
"""
PARES = {
    "Inntuitivo — Tu agente de ventas": "Inntuitivo — Your sales agent",
    "Un agente que busca clientes para ti.": "An agent that finds customers for you.",
    "Hola mundo": "Hello world", "Apollo es otro": "Apollo is different", "Nuestros aliados": "Our allies", "Tu plataforma": "Your platform",
    "Precio fijo": "Fixed rate", "Logo de la empresa": "Company mark", "No pudimos guardar tu firma.": "We couldn't save your signature.",
    "Escribe tu sitio y {{0}}lee los términos{{/0}}.": "Type your site and {{0}}read the terms{{/0}}.",
}


def sitio(pares=None, pagina=PAGINA):
    d = Path(tempfile.mkdtemp())
    (d / "ops/i18n").mkdir(parents=True)
    (d / "index.html").write_text(pagina % ZONAS, encoding="utf-8")
    (d / "idioma.js").write_text("", encoding="utf-8")
    (d / "logo.png").write_bytes(b"x")
    (d / "ops/i18n/permitidos.json").write_text(json.dumps({"nombres": ["Inntuitivo", "Apollo"], "frases": []}), encoding="utf-8")
    cat = {i18n.clave(es): {"es": es, "en": en, "tipo": "html"} for es, en in (PARES if pares is None else pares).items()}
    i18n.escribir_cat(cat, d)
    return d


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.d = None

    def tearDown(self):
        if self.d:
            shutil.rmtree(self.d, ignore_errors=True)

    def revisar(self, d):
        return i18n.revisar(d, PAG)

    def test_sitio_limpio_pasa_y_el_enlace_apunta_al_par_en_ingles(self):
        self.d = sitio()
        self.assertEqual(i18n.cmd_build(self.d, PAG), 0)
        self.assertEqual(self.revisar(self.d), [])
        en = (self.d / "en/index.html").read_text(encoding="utf-8")
        self.assertIn('<html lang="en">', en)
        self.assertIn('href="/en/terminos.html"', en)
        self.assertIn('data-idioma="es" href="/"', en)
        self.assertIn("read the terms", en)
        self.assertIn('window.I18N={"No pudimos guardar tu firma.": "We couldn\'t save your signature."}', en)

    def test_pagina_con_spanglish_a_proposito_falla(self):
        pares = dict(PARES)
        pares["Un agente que busca clientes para ti."] = "An agent que busca clientes para ti."  # Spanglish
        pares["Precio fijo"] = "Precio fixed"
        self.d = sitio(pares)
        i18n.cmd_build(self.d, PAG)
        err = self.revisar(self.d)
        self.assertTrue(any("español en la página en inglés" in e and "busca clientes" in e for e in err), err)
        self.assertTrue(any("Precio fixed" in e for e in err), err)

    def test_un_ejemplo_con_forma_de_direccion_en_espanol_falla_en_ingles(self):
        for malo in ("correo@empresa.com", "administrador@tuempresa.com", "mail.tuproveedor.com"):
            self.assertTrue(i18n.problemas_pagina(f'<input placeholder="{malo}">', "en", []), malo)
            self.assertFalse(i18n.problemas_pagina(f'<input placeholder="{malo}">', "es", []), malo)
        self.assertFalse(i18n.problemas_pagina('<input placeholder="youremail@yourcompany.com">', "en", []))

    def test_falta_un_par_no_publica_y_se_reporta(self):
        pares = dict(PARES)
        del pares["Hola mundo"]
        self.d = sitio(pares)
        self.assertEqual(i18n.cmd_build(self.d, PAG), 1)
        self.assertTrue(any("falta el par en inglés de 'Hola mundo'" in e for e in self.revisar(self.d)))

    def test_en_editado_a_mano_se_detecta(self):
        self.d = sitio()
        i18n.cmd_build(self.d, PAG)
        p = self.d / "en/index.html"
        p.write_text(p.read_text(encoding="utf-8").replace("Hello world", "Hello there"), encoding="utf-8")
        self.assertTrue(any("no coincide con lo que genera el catálogo" in e for e in self.revisar(self.d)))

    def test_indexacion_canonica_propia_y_sitemap_sin_noindex_ni_404(self):
        self.d = sitio(pagina=PAGINA.replace('<link rel="canonical" href="https://www.inntuitivo.com/">', ""))
        i18n.cmd_build(self.d, PAG)
        self.assertTrue(any("index.html: la canónica" in e for e in self.revisar(self.d)))
        self.assertTrue(any("en/index.html: la canónica" in e for e in self.revisar(self.d)))
        mapa = self.d / "sitemap.xml"
        mapa.write_text("<urlset><loc>https://www.inntuitivo.com/</loc></urlset>", encoding="utf-8")
        self.assertEqual(i18n.revisar_sitemap(self.d), [])
        (self.d / "index.html").write_text('<meta name="robots" content="noindex,nofollow">', encoding="utf-8")
        self.assertTrue(any("tiene noindex" in e for e in i18n.revisar_sitemap(self.d)))
        mapa.write_text("<urlset><loc>https://www.inntuitivo.com/no.html</loc></urlset>", encoding="utf-8")
        self.assertTrue(any("daría 404" in e for e in i18n.revisar_sitemap(self.d)))
        mapa.write_text("<urlset></urlset>", encoding="utf-8")
        self.assertTrue(any("ninguna dirección" in e for e in i18n.revisar_sitemap(self.d)))

    def test_falta_el_selector(self):
        self.d = sitio(pagina=PAGINA.replace('data-idioma="en"', 'data-x="en"'))
        self.assertTrue(any("selector" in e for e in self.revisar(self.d)))

    def test_zona_bloqueada_que_cambia_mas_que_el_texto_falla(self):
        self.d = sitio()
        i18n.cmd_build(self.d, PAG)
        p = self.d / "en/index.html"
        p.write_text(p.read_text(encoding="utf-8").replace("<h1>Hello world</h1>", "<h1>Hello world</h1><div></div>"), encoding="utf-8")
        self.assertTrue(any("zona bloqueada hero" in e for e in self.revisar(self.d)))

    def test_ingles_en_la_pagina_en_espanol_falla(self):
        self.d = sitio(pagina=PAGINA.replace("Escribe tu sitio y", "Write your site and the"))
        self.assertTrue(any("inglés en la página en español" in e for e in self.revisar(self.d)))

    def test_la_categoria_del_hero_en_ingles_en_la_pagina_en_espanol_falla(self):
        # 10-dic-2026: la etiqueta de categoría del hero ya no es una frase permitida en español; en inglés sigue siéndolo.
        self.d = sitio(pagina=PAGINA.replace("Escribe tu sitio y", "The Autonomous Revenue Platform. Escribe tu sitio y"))
        self.assertTrue(any("inglés en la página en español" in e for e in self.revisar(self.d)))
        real = Path(__file__).resolve().parents[2]
        self.assertNotIn("The Autonomous Revenue Platform", i18n.cargar_permitidos(real))
        self.assertIn('<span class="eyebrow">La plataforma autónoma de ventas</span>', (real / "index.html").read_text(encoding="utf-8"))
        self.assertIn('<span class="eyebrow">The Autonomous Revenue Platform</span>', (real / "en/index.html").read_text(encoding="utf-8"))

    def test_texto_de_javascript_sin_T_falla(self):
        self.d = sitio(pagina=PAGINA.replace("var c = 'btn btn-primario';", "var c = 'Intenta de nuevo en un momento.';"))
        self.assertTrue(any("JavaScript sin T" in e and "Intenta de nuevo" in e for e in self.revisar(self.d)))

    def test_codigo_de_javascript_no_cuenta_como_texto(self):
        self.assertFalse(i18n.es_texto("btn btn-primario"))
        self.assertFalse(i18n.es_texto("section:not(#prueba), .paso"))
        self.assertFalse(i18n.es_texto("position:fixed;left:50%"))
        self.assertTrue(i18n.es_texto("Intenta de nuevo."))
        self.assertTrue(i18n.es_texto("tu correo"))

    def test_traducir_rechaza_marcadores_rotos_y_respeta_el_tope(self):
        self.d = sitio({})
        llamadas = []

        def falso(prompt, modelo, gasto):
            llamadas.append(1)
            gasto[0] += 0.02
            return {k: "X" for k in json.loads(prompt[prompt.index("{"):])} if "Revisa" not in prompt[:400] else {}
        # modelo que devuelve marcadores rotos: no se guarda nada y el resultado es falla
        self.assertEqual(i18n.cmd_traducir(0.5, self.d, falso, PAG), 1)
        self.assertEqual(i18n.leer_cat(self.d).get(i18n.clave("Hola mundo"), {}).get("en"), None)

    def test_ruta_relativa_inexistente_desde_en_falla_y_marcadores_cruzados_no_pasan(self):
        pagina = PAGINA.replace('<img src="logo.png"', '<script src="script-que-no-existe.js"></script><img src="logo.png"')
        self.d = sitio(pagina=pagina)
        i18n.cmd_build(self.d, PAG)
        self.assertTrue(any("script-que-no-existe" in e for e in self.revisar(self.d)))
        self.assertTrue(i18n.anidado_ok("{{0}}a{{1}}b{{/1}}{{/0}}"))
        self.assertFalse(i18n.anidado_ok("{{0}}a{{1}}b{{/0}}{{/1}}"))

    def test_vivo_detecta_spanglish_en_lo_publicado(self):
        carpeta = Path(tempfile.mkdtemp())
        self.d = carpeta
        (carpeta / "en-index.html").write_text(PAGINA.replace('lang="es"', 'lang="en"') % ZONAS, encoding="utf-8")
        self.assertEqual(i18n.main(["i18n", "vivo", str(carpeta)]), 1)

    def test_el_chequeo_en_vivo_anota_la_falla_de_una_pagina_en_espanol(self):
        src = (Path(__file__).resolve().parents[2] / "chequeo-en-vivo.sh").read_text(encoding="utf-8")
        self.assertIn('fallas+=("$ues responde $CODIGO (se esperaba 200)")', src)

    def test_vivo_falla_con_una_carpeta_vacia_o_de_una_sola_pagina(self):
        import contextlib, io
        carpeta = Path(tempfile.mkdtemp())
        self.d = carpeta
        for _ in range(2):
            salida = io.StringIO()
            with contextlib.redirect_stdout(salida):
                self.assertEqual(i18n.main(["i18n", "vivo", str(carpeta)]), 1)
            self.assertIn("I18N_VIVO_FALLA", salida.getvalue())
            self.assertNotIn("I18N_VIVO_OK", salida.getvalue())
            (carpeta / "en-index.html").write_text(PAGINA.replace('lang="es"', 'lang="en"') % ZONAS, encoding="utf-8")


class RayasEn(unittest.TestCase):
    def test_inciso_a_parentesis_y_raya_suelta_con_espacios(self):
        self.assertEqual(i18n.rayas_en("Large corporations —banks, chains— that don't publish."), "Large corporations (banks, chains) that don't publish.")
        self.assertEqual(i18n.rayas_en("Terms of Service — Inntuitivo"), "Terms of Service — Inntuitivo")
        self.assertEqual(i18n.rayas_en("One price—for the whole team"), "One price — for the whole team")
        self.assertEqual(i18n.rayas_en("A — b — c"), "A — b — c")
        self.assertEqual(i18n.rayas_en("Between $400 and $1.500 a month, 1.565 firms"), "Between $400 and $1,500 a month, 1,565 firms")
        self.assertEqual(i18n.rayas_en("Version 1.5 and 12.345.678"), "Version 1.5 and 12.345.678")


if __name__ == "__main__":
    unittest.main()
