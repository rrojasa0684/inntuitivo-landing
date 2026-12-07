#!/usr/bin/env python3
"""Landing bilingüe es/en (fase 1, 2-dic-2026).

Las páginas en español son la fuente. De cada una se sacan los textos visibles
(bloques con sus etiquetas en línea, atributos, JSON-LD y los textos de JavaScript
envueltos en T("...")). El catálogo `catalogo.json` guarda, por texto, su par en
inglés. `build` escribe `en/` con el mismo HTML y el catálogo (nunca a mano);
`check` exige que todo tenga par, que no haya Spanglish, que la selección de
idioma esté y que `en/` esté al día; `traducir` llena lo que falta con el modelo.

Uso: i18n.py build | check | traducir [--tope USD] | sitemap
"""
import hashlib, html, json, os, re, subprocess, sys, tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent
SITIO = "https://www.inntuitivo.com"
PAGINAS = ["index.html", "onboarding.html", "cancelar.html", "borrar.html", "privacidad.html", "terminos.html", "404.html"]  # panel/ solo redirige a api.inntuitivo.com (fase 2)
SITEMAP_PAGINAS = ["index.html", "privacidad.html", "terminos.html"]

VOID = set("area base br col embed hr img input link meta param source track wbr".split())
INLINE = set("a b strong em i u s span br small sup sub code mark abbr label option button img wbr kbd cite q time bdi "
             "svg path circle g rect line polyline polygon use defs ellipse".split())
ATRIBUTOS = ("alt", "title", "aria-label", "placeholder")
META_TEXTO = {"description", "og:title", "og:description", "og:image:alt", "twitter:title", "twitter:description", "twitter:image:alt"}
JSONLD_NO = {"@type", "@context", "@id", "url", "image", "logo", "sameAs", "priceCurrency", "price", "availability", "email", "telephone"}
TOKEN = re.compile(r'<!--.*?-->|<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<![^>]*>'
                   r'|</?[a-zA-Z](?:"[^"]*"|\'[^\']*\'|[^>"\'])*>|[^<]+|<', re.S)
JS_IGNORAR = {"en", "es", "idioma", "Audiowide", "Century Gothic", "Jost", "English", "AWS", "OpenAI", "Claude", "Grok", "Mural", "Miro", "SCRUMstudy", "Catalitec", "Mercately",
              "POST", "GET", "Content-Type", "X-Limite", "Retry-After", "IntersectionObserver", "ResizeObserver", "DOMContentLoaded", "Error", "<angle>",
              "translateY(", "perspective(600px) rotateY(", "deg) rotateX(", "Microsoft for Startups Founders Hub", "Google for Startups", "Claude for Startups",
              "HubSpot for Startups", "Advice Legal", "Bridge for Billions", "Mercately Partners"}
LETRA = re.compile(r"[^\W\d_]")
ES_FUERTES = set("de la el los las que para con por una tu tus del más sin como cuando hay pero porque sus nos ya muy desde entre sobre hasta "
                 "tienes puedes cada todo todos también donde esto esta este estos mi mis se es en un lo al su unos unas y o".split()) - {"y", "o"}
EN_FUERTES = set("the and with your you are our from this that will have has not can what how when where which is it be of".split())


# ---------------------------------------------------------------- utilidades
def norm(t):
    return re.sub(r"\s+", " ", t).strip()


def rayas_en(t):
    """Inglés: el inciso entre rayas pegadas (—x—, estilo español) pasa a paréntesis (conserva el sentido, también en lo legal) y la raya suelta queda con espacios (2-dic-2026, defecto de la fase 1)."""
    t = re.sub(r"\s—(?=\S)([^—<>]+?)(?<=\S)—(?=[\s,.;:)])", lambda m: " (" + m.group(1) + ")", t)
    t = re.sub(r"(?<![\d.,])(\d{1,3})\.(\d{3})(?![\d.])", r"\1,\2", t)   # miles: «$1.500» (español) -> «$1,500» (inglés)
    return re.sub(r"(?<=\S)—(?=\S)", " — ", t)


def clave(t):
    return hashlib.sha1(norm(t).encode("utf-8")).hexdigest()[:12]


def tiene_letras(t):
    return bool(LETRA.search(re.sub(r"&[#\w]+;", "", re.sub(r"\{\{[^}]*\}\}", "", t))))


def marcadores(t):
    return sorted(re.findall(r"\{\{[^}]*\}\}|\{\w+\}", t))


def cargar_permitidos(raiz=RAIZ):
    p = Path(raiz) / "ops/i18n/permitidos.json"
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return sorted(d.get("nombres", []) + d.get("frases", []), key=len, reverse=True)


def sin_permitidos(t, perm, direcciones=True):
    t = html.unescape(re.sub(r"\{\{[^}]*\}\}|\{\w+\}|<[^>]+>", " ", t))
    if direcciones:  # direcciones de las fuentes citadas; un ejemplo como tusitio.com sí es texto para traducir
        t = re.sub(r"[\w.-]+\.(?:io|com|ai|org|net)\S*", " ", t)
    for n in perm:
        t = re.sub(r"(?<!\w)" + re.escape(n) + r"(?!\w)", " ", t, flags=re.I)
    return t


def parece_es(t, perm, direcciones=True):
    t = sin_permitidos(t, perm, direcciones)
    return bool(re.search(r"[áéíóúñ¿¡ü]", t, re.I)) or bool(set(re.findall(r"[a-záéíóúñ]+", t.lower())) & ES_FUERTES)


def parece_en(t, perm):
    t = sin_permitidos(t, perm)
    return bool(set(re.findall(r"[a-z']+", t.lower())) & EN_FUERTES)


def anidado_ok(t):
    """Los marcadores {{n}} ... {{/n}} abren y cierran en orden, como etiquetas."""
    pila = []
    for m in re.finditer(r"\{\{(/?)(\d+)(/?)\}\}", t):
        if m.group(3):
            continue
        if not m.group(1):
            pila.append(m.group(2))
        elif not pila or pila.pop() != m.group(2):
            return False
    return not pila


def residuo(es, en, perm, comp):
    """Palabras de 4 letras o más que están igual en el español y en su traducción (salvo nombres y palabras iguales en los dos idiomas)."""
    def pal(t):
        return set(re.findall(r"[^\W\d_]{4,}", sin_permitidos(t, perm).lower()))
    return sorted((pal(es) & pal(en)) - comp)


def url_es(pag):
    if pag == "index.html":
        return "/"
    return "/" + (pag[:-10] if pag.endswith("/index.html") else pag)


def url_en(pag):
    return "/en" + url_es(pag) if pag != "index.html" else "/en/"


def pag_de_url(u):
    """Página de PAGINAS a la que apunta un enlace interno (sin ancla), o None."""
    u = re.sub(r"^https?://(www\.)?inntuitivo\.com", "", u.split("#")[0].split("?")[0]) or "/"
    if u.startswith("/en/"):
        return None
    u = u.lstrip("/")
    for c in (u, u + "index.html" if u.endswith("/") or u == "" else None):
        if c in PAGINAS:
            return c
    return None


# ---------------------------------------------------------------- árbol
class N:
    __slots__ = ("tipo", "tag", "ab", "cierre", "kids", "cuerpo")

    def __init__(s, tipo, tag="", ab="", cierre="", kids=None, cuerpo=""):
        s.tipo, s.tag, s.ab, s.cierre, s.kids, s.cuerpo = tipo, tag, ab, cierre, kids or [], cuerpo


def parsear(src):
    raiz = N("el", "#raiz")
    pila = [raiz]
    for m in TOKEN.finditer(src):
        t = m.group(0)
        if t.startswith("<!--") or t.startswith("<!"):
            pila[-1].kids.append(N("com", ab=t))
        elif re.match(r"<(script|style)\b", t, re.I):
            g = re.match(r"(<(script|style)\b[^>]*>)(.*?)(</\2>)$", t, re.S | re.I)
            pila[-1].kids.append(N("raw", g.group(2).lower(), g.group(1), g.group(4), cuerpo=g.group(3)))
        elif t.startswith("</"):
            tag = re.match(r"</([a-zA-Z0-9:-]+)", t).group(1).lower()
            for i in range(len(pila) - 1, 0, -1):
                if pila[i].tag == tag:
                    pila[i].cierre = t
                    del pila[i:]
                    break
            else:
                pila[-1].kids.append(N("com", ab=t))
        elif t.startswith("<") and len(t) > 1 and t[1].isalpha():
            tag = re.match(r"<([a-zA-Z0-9:-]+)", t).group(1).lower()
            n = N("el", tag, t)
            pila[-1].kids.append(n)
            if tag not in VOID and not t.endswith("/>"):
                pila.append(n)
        else:
            pila[-1].kids.append(N("txt", ab=t))
    return raiz


def serializar(n):
    if n.tipo in ("txt", "com"):
        return n.ab
    if n.tipo == "raw":
        return n.ab + n.cuerpo + n.cierre
    return n.ab + "".join(serializar(k) for k in n.kids) + n.cierre


def solo_inline(n):
    for k in n.kids:
        if k.tipo == "el" and (k.tag not in INLINE or not solo_inline(k)):
            return False
        if k.tipo == "raw":
            return False
    return True


def sin_traducir(n):
    return n.tipo == "el" and re.search(r'\btranslate="no"', n.ab) is not None


# ---------------------------------------------------------------- contexto de proceso
class Ctx:
    """modo 'sacar': junta textos; modo 'en': escribe la versión en inglés."""

    def __init__(s, modo, cat, pag, raiz=RAIZ):
        s.modo, s.cat, s.pag, s.raiz = modo, cat, pag, raiz
        s.textos = {}  # clave -> (es, tipo)
        s.js = {}      # es -> en (para I18N)
        s.faltan = []

    def texto(s, es, tipo):
        es = norm(es)
        k = clave(es)
        if k in s.textos and s.textos[k][1] != tipo:
            tipo = "mixto"
        s.textos[k] = (es, tipo) if k not in s.textos or tipo == "mixto" else s.textos[k]
        if s.modo == "en":
            e = s.cat.get(k, {}).get("en")
            if not e:
                s.faltan.append(es)
                return es
            return rayas_en(e)
        return es


def tr_tag(raw, cx):
    """Traduce atributos de una etiqueta; en modo en, además ajusta idioma y enlaces."""
    if raw.startswith("</"):
        return raw
    meta_ok = False
    if re.match(r"<meta\b", raw, re.I):
        m = re.search(r'\b(?:name|property)="([^"]*)"', raw)
        meta_ok = bool(m and m.group(1) in META_TEXTO)

    def sub(m):
        pre, nombre, igual, q, valor = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        if (nombre.lower() in ATRIBUTOS or (meta_ok and nombre.lower() == "content")) and tiene_letras(valor):
            valor = cx.texto(valor, "attr")
            if cx.modo == "en":
                valor = valor.replace(q, "&quot;" if q == '"' else "&#39;")
        return pre + nombre + igual + q + valor + q
    out = re.sub(r"(\s)([\w:-]+)(\s*=\s*)([\"'])(.*?)\4", sub, raw, flags=re.S)
    if cx.modo == "en" and re.match(r"<[a-zA-Z]", out):
        out = ajustes_en(out, cx)
    return out


def ajustes_en(raw, cx):
    tag = re.match(r"<([a-zA-Z0-9:-]+)", raw).group(1).lower()
    if tag == "html":
        return re.sub(r'\blang="es"', 'lang="en"', raw)
    if tag == "meta":
        if re.search(r'property="og:locale"', raw):
            return re.sub(r'content="[^"]*"', 'content="en_US"', raw)
        if re.search(r'property="og:url"', raw):
            return re.sub(r'content="([^"]*)"', lambda m: 'content="' + a_en(m.group(1)) + '"', raw)
    if tag == "link" and re.search(r'rel="canonical"', raw):
        return re.sub(r'href="([^"]*)"', lambda m: 'href="' + a_en(m.group(1)) + '"', raw)
    if tag in ("a", "link", "img", "script", "source", "form", "iframe"):
        if tag == "link" and re.search(r'rel="alternate"', raw):
            return raw

        def sub(m):
            nom, q, v = m.group(1), m.group(2), m.group(3)
            return nom + "=" + q + a_en(v, tag) + q
        return re.sub(r"\b(href|src|action)=([\"'])(.*?)\2", sub, raw, flags=re.S)
    return raw


def a_en(v, tag=""):
    """Enlace de la versión en español -> el mismo en la versión en inglés."""
    if re.match(r"(#|mailto:|tel:|javascript:|data:|//)", v) or v == "":
        return v
    if re.match(r"https?://", v):
        if re.match(r"https?://(www\.)?inntuitivo\.com", v):
            p = pag_de_url(v)
            if p:
                resto = v[len(re.match(r"https?://(www\.)?inntuitivo\.com", v).group(0)):]
                base = re.split(r"[#?]", resto)[0]
                return SITIO + url_en(p) + resto[len(base):]
        if re.match(r"https?://api\.inntuitivo\.com(/|$)", v) and tag in ("a", ""):   # la API y el panel abren en inglés (idioma.js agrega lo mismo a los formularios)
            antes, _, ancla = v.partition("#")
            return antes + ("&" if "?" in antes else "?") + "idioma=en" + ("#" + ancla if ancla else "")
        return v
    if not v.startswith("/"):
        v = "/" + v
    p = pag_de_url(v)
    if p:
        resto = v[len(re.split(r"[#?]", v)[0]):]
        return url_en(p) + resto
    return v


# ---------------------------------------------------------------- segmentos
def selector_es():
    return ('<a class="idioma-sel" data-idioma="es" href="%s" hreflang="es" lang="es" translate="no" aria-label="Español" title="Español">ES</a>')


def fijo(n, cx):
    """Elemento translate="no": igual en los dos idiomas, salvo el selector, que apunta al otro."""
    if cx.modo == "en" and 'data-idioma="en"' in n.ab:
        return selector_es() % url_es(cx.pag)
    return serializar(n)


def plantilla(kids, cx):
    """Texto con las etiquetas en línea como {{n}}, {{/n}}, {{n/}}; devuelve (plantilla, etiquetas, cierres)."""
    partes, tags, cierres = [], [], {}

    def rec(ks):
        for k in ks:
            if k.tipo == "txt":
                partes.append(k.ab)
            elif k.tipo == "com":
                tags.append(k.ab)
                partes.append("{{%d/}}" % (len(tags) - 1))
            elif k.tipo == "el":
                tags.append(k.ab)
                i = len(tags) - 1
                if k.tag in VOID or k.ab.endswith("/>"):
                    partes.append("{{%d/}}" % i)
                elif sin_traducir(k):
                    tags[i] = fijo(k, cx)
                    partes.append("{{%d/}}" % i)
                else:
                    partes.append("{{%d}}" % i)
                    rec(k.kids)
                    partes.append("{{/%d}}" % i)
                    cierres[i] = k.cierre
    rec(kids)
    return "".join(partes), tags, cierres


def unir(tpl, tags, cierres, cx):
    def sub(m):
        i = int(m.group(2))
        if m.group(1) == "/":
            return cierres.get(i, "")
        t = tags[i]
        return tr_tag(t, cx) if re.match(r"<[a-zA-Z]", t) and t.count("<") == 1 else t
    return re.sub(r"\{\{(/?)(\d+)/?\}\}", sub, tpl)


def segmento(kids, cx):
    """Devuelve el HTML de `kids` con su texto traducido (modo en) o igual (sacar)."""
    tpl, tags, cierres = plantilla(kids, cx)
    lead = re.match(r"\s*", tpl).group(0)
    trail = re.search(r"\s*$", tpl).group(0)
    nucleo = tpl.strip()
    if not tiene_letras(nucleo):
        return unir(rayas_en(tpl) if cx.modo == "en" else tpl, tags, cierres, cx)   # cifras como «$450–$1.565»: el inglés lleva la coma de miles
    res = cx.texto(nucleo, "html")
    return lead + unir(res, tags, cierres, cx) + trail


def proc(n, cx, dentro_ok=True):
    t = n.tipo
    if t == "com" and cx.modo == "en" and n.ab.startswith("<!--"):
        return ""  # los comentarios (p. ej. el baseline que reescribe el hook) no viajan a en/
    if t in ("txt", "com"):
        return n.ab
    if t == "raw":
        return proc_raw(n, cx)
    if n.tag == "#raiz":
        return "".join(proc(k, cx) for k in n.kids)
    if sin_traducir(n):
        return fijo(n, cx)
    ab = tr_tag(n.ab, cx)
    if n.tag not in VOID and solo_inline(n) and tiene_letras(re.sub(r"<[^>]+>", "", serializar(n)[len(n.ab):])):
        return ab + segmento(n.kids, cx) + n.cierre
    # contenedor: recorre; los textos sueltos con letras son segmentos propios
    out = []
    for k in n.kids:
        if k.tipo == "txt" and tiene_letras(k.ab):
            out.append(segmento([k], cx))
        elif k.tipo == "txt" and cx.modo == "en":
            out.append(rayas_en(k.ab))   # cifras sin letras («$450–$1.565»): coma de miles en inglés
        else:
            out.append(proc(k, cx))
    return ab + "".join(out) + n.cierre


def decodificar_js(q, inner):
    try:
        if q == "'":
            inner = inner.replace("\\'", "'").replace('"', '\\"')
        return json.loads('"' + inner + '"')
    except Exception:
        return None


T_LLAMADA = re.compile(r"""\bTF?\(\s*(['"])((?:\\.|(?!\1)[^\\\n])*)\1\s*[,)]""")


def proc_raw(n, cx):
    if n.tag == "style":
        return serializar(n)
    if "application/ld+json" in n.ab:
        return n.ab + proc_ld(n.cuerpo, cx) + n.cierre
    cuerpo = n.cuerpo
    m = re.search(r'\bsrc="([^"?]+)', n.ab)
    if m:  # script externo propio (geo-chips.js): sus T("...") también entran al mapa del idioma
        ruta = Path(cx.raiz) / m.group(1).lstrip("/")
        cuerpo = ruta.read_text(encoding="utf-8") if not m.group(1).startswith("http") and ruta.is_file() else ""
    for m in T_LLAMADA.finditer(cuerpo):
        es = decodificar_js(m.group(1), m.group(2))
        if es is not None:
            en = cx.texto(es, "js")  # los espacios de los bordes se conservan: son parte de una frase armada con +
            cx.js[es] = re.match(r"\s*", es).group(0) + en + re.search(r"\s*$", es).group(0)
    if cx.modo != "en":
        return serializar(n)
    ab = ajustes_en(n.ab, cx) if "src=" in n.ab else n.ab
    return ab + (n.cuerpo if "src=" in n.ab else re.sub(r"fetch\((['\"])(?!/|https?:)", r"fetch(\1/", n.cuerpo)) + n.cierre


def proc_ld(cuerpo, cx):
    try:
        d = json.loads(cuerpo)
    except Exception:
        return cuerpo

    def rec(o, k=""):
        if isinstance(o, dict):
            return {a: rec(b, a) for a, b in o.items()}
        if isinstance(o, list):
            return [rec(b, k) for b in o]
        if isinstance(o, str):
            if k == "inLanguage":
                return "en" if cx.modo == "en" else o
            if k in JSONLD_NO or o.startswith("http") or not tiene_letras(o):
                if cx.modo == "en" and k == "url":
                    return a_en(o)
                return o
            return cx.texto(o, "ld")
        return o
    nuevo = rec(d)
    if cx.modo == "sacar":
        return cuerpo
    return "\n" + json.dumps(nuevo, ensure_ascii=False, indent=2) + "\n"


# ---------------------------------------------------------------- catálogo
def ruta_cat(raiz):
    return Path(raiz) / "ops/i18n/catalogo.json"


def leer_cat(raiz=RAIZ):
    p = ruta_cat(raiz)
    return json.loads(p.read_text(encoding="utf-8"))["entradas"] if p.exists() else {}


def escribir_cat(cat, raiz=RAIZ):
    p = ruta_cat(raiz)
    p.write_text(json.dumps({"version": 1, "entradas": dict(sorted(cat.items()))}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def sacar_todo(raiz=RAIZ, paginas=PAGINAS):
    todo = {}
    for p in paginas:
        src = (Path(raiz) / p).read_text(encoding="utf-8")
        arbol = parsear(src)
        assert serializar(arbol) == src, "el analizador no es fiel: " + p
        cx = Ctx("sacar", {}, p)
        proc(arbol, cx)
        for k, v in cx.textos.items():
            todo.setdefault(k, v)
    return todo


def construir(pag, raiz=RAIZ, cat=None):
    cat = cat if cat is not None else leer_cat(raiz)
    src = (Path(raiz) / pag).read_text(encoding="utf-8")
    cx = Ctx("en", cat, pag, raiz)
    out = proc(parsear(src), cx)
    if cx.js:
        mapa = json.dumps(cx.js, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
        marca = re.search(r'<script[^>]*\bsrc="/?idioma\.js(\?v=\w+)?"[^>]*></script>', out)
        bloque = "<script>window.I18N=%s;</script>\n" % mapa
        out = out[:marca.start()] + bloque + out[marca.start():] if marca else out.replace("</head>", bloque + "</head>", 1)
    return out, cx.faltan


# ---------------------------------------------------------------- revisión
def esqueleto_zonas(html_):
    html_ = re.sub(r"<!--.*?-->", "", html_, flags=re.S)
    ZONAS = [("hero", '<header class="hero">', "</header>"), ("apollo", '<section id="apollo">', "</section>"),
             ("partners", '<section class="partners" id="partners"', "</section>"), ("banner", '<div class="banner-marca">', "</section>"),
             ("precio", '<section id="precio">', "</section>")]
    res = {}
    for nom, ini, fin in ZONAS:
        if html_.count(ini) != 1:
            res[nom] = None
            continue
        a = html_.index(ini)
        z = html_[a:html_.index(fin, a) + len(fin)]
        z = re.sub(r'(\s(?:alt|title|aria-label|placeholder)=)("[^"]*")', r'\1""', z)
        z = re.sub(r">[^<]+<", "><", z)
        z = re.sub(r"\s+", " ", z)
        z = re.sub(r'\s(href|src)="[^"]*"', "", z)
        res[nom] = hashlib.sha256(z.encode()).hexdigest()
    return res


def textos_visibles(src, perm=None):
    """Textos (segmentos, atributos, JSON-LD y literales de JS) tal como se ven en una página ya escrita."""
    arbol = parsear(src)
    cx = Ctx("sacar", {}, "")
    proc(arbol, cx)
    return [v[0] for v in cx.textos.values()]


def lexer_js(cuerpo):
    """Literales de cadena de un script: (inicio, fin, comilla, texto crudo). Salta comentarios y regex."""
    i, n, res, prev = 0, len(cuerpo), [], ""
    while i < n:
        c = cuerpo[i]
        if c == "/" and cuerpo[i:i + 2] == "//":
            j = cuerpo.find("\n", i)
            i = n if j < 0 else j
            continue
        if c == "/" and cuerpo[i:i + 2] == "/*":
            j = cuerpo.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == "/" and prev in "(,=:[!&|?{};":
            j = i + 1
            while j < n and cuerpo[j] != "\n":
                if cuerpo[j] == "\\":
                    j += 2
                    continue
                if cuerpo[j] == "[":
                    while j < n and cuerpo[j] != "]":
                        j += 2 if cuerpo[j] == "\\" else 1
                if cuerpo[j] == "/":
                    break
                j += 1
            i = j + 1
            prev = "x"
            continue
        if c in "'\"`":
            j = i + 1
            while j < n and cuerpo[j] != c:
                j += 2 if cuerpo[j] == "\\" else 1
            res.append((i, j + 1, c, cuerpo[i + 1:j]))
            i, prev = j + 1, "x"
            continue
        if not c.isspace():
            prev = c
        i += 1
    return res


def literales_sin_envolver(cuerpo, perm):
    """Textos de un script que parecen español y no van dentro de T(...)."""
    return [t for _, _, t in literales_es(cuerpo, perm)]


def literales_es(cuerpo, perm):
    """(inicio, fin, texto) de las cadenas de un script que parecen español y no van dentro de T(...)."""
    mal = []
    for a, b, q, crudo in lexer_js(cuerpo):
        if q == "`":
            continue
        antes = cuerpo[:a].rstrip()
        despues = cuerpo[b:].lstrip()
        if re.search(r"\bTF?\($", antes) and despues[:1] in (")", ","):
            continue
        txt = decodificar_js(q, crudo) or crudo
        if es_texto(txt):
            mal.append((a, b, txt))
    return mal


def es_texto(txt):
    """¿Esta cadena de JavaScript es un texto para el usuario (y no código, CSS, un selector o una dirección)?"""
    if txt.strip() in JS_IGNORAR or re.match(r"(https?:|mailto:|\.|#|/|\?|&)", txt) or re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+", txt):
        return False
    if re.search(r"(^|[\s,>])[.#][A-Za-z_-]|:not\(|\[[a-z-]+[=\]]|^\((prefers|min-|max-)|^[a-z-]+:[^\s]|^\S+@\S+\.\S+$", txt):
        return False  # selector, media query, declaración de CSS, correo
    if re.fullmatch(r"[\d\s.%,()pxdeg-]+", txt) or re.fullmatch(r"px \d+px rgba\([\d,.]+\)", txt) or txt == "tu":
        return False
    plano = re.sub(r"</?[a-zA-Z][^>]*>?|&[#\w]+;", "", txt).strip()
    if len(re.findall(r"[^\W\d_]", plano)) < 2 or '="' in plano:
        return False
    if "<" not in txt and ">" not in txt and re.fullmatch(r"[a-z0-9_.:#/\-\[\]=*+~ ]+", plano) and not (set(plano.split()) & ES_FUERTES):
        return False  # clases y eventos: no es texto
    return True


EJEMPLO_ES = re.compile(r"correo|empresa|proveedor|dominio|tusitio|nombre|administrador", re.I)


def problemas_pagina(src, lang, perm, cat=None):
    """Spanglish de una página ya escrita: lista de textos del otro idioma."""
    # 7-dic: un texto de ejemplo con forma de dirección (administrador@tuempresa.com) no lo ve la regla de palabras
    mal = [("ejemplo en español en la página en inglés", v) for v in re.findall(r'placeholder="([^"]*)"', src) if lang == "en" and EJEMPLO_ES.search(v)]
    arbol = parsear(src)
    cx = Ctx("sacar", {}, "")
    proc(arbol, cx)
    for es, tipo in cx.textos.values():
        if tipo == "js" and lang == "en":
            continue  # la llave de T("...") sigue en español; su valor en inglés se revisa en I18N
        if lang == "en" and parece_es(es, perm):
            mal.append(("texto en español en la página en inglés", es))
        if lang == "es" and parece_en(es, perm):
            mal.append(("texto en inglés en la página en español", es))

    def scripts(n):
        for k in n.kids:
            if k.tipo == "raw" and k.tag == "script" and "src=" not in k.ab and "ld+json" not in k.ab:
                yield k
            elif k.tipo == "el":
                yield from scripts(k)
    for s in scripts(arbol):
        m = re.match(r"window\.I18N=(\{.*\});$", s.cuerpo.strip(), re.S)
        if m:  # el mapa que escribe build: sus valores son lo que ve quien lee en inglés
            if lang == "en":
                try:
                    for ve in json.loads(m.group(1)).values():
                        if parece_es(ve, perm):
                            mal.append(("texto de JavaScript en español en inglés", ve))
                except Exception:
                    mal.append(("mapa I18N ilegible", m.group(1)[:60]))
            continue
        for t in literales_sin_envolver(s.cuerpo, perm):
            mal.append(("texto de JavaScript sin T(...)", t))
    return mal


def sin_indexar(src):
    return bool(re.search(r'<meta[^>]*name="robots"[^>]*noindex', src, re.I))


def canonica_mal(src, url):
    """6-dic (Search Console): una sola canónica y es la propia."""
    hallada = re.findall(r'<link[^>]*rel="canonical"[^>]*href="([^"]*)"', src)
    return None if hallada == [SITIO + url] else f"la canónica debe ser solo {SITIO + url} y es {hallada or 'ninguna'}"


def revisar_sitemap(raiz=RAIZ):
    """Cada URL del sitemap existe en el repo (si no, 404) y se deja indexar. Sin ninguna URL revisada, falla."""
    ruta = Path(raiz) / "sitemap.xml"
    locs = re.findall(r"<loc>([^<]*)</loc>", ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    errores = [] if locs else ["sitemap.xml: no trae ninguna dirección"]
    for loc in locs:
        u = loc[len(SITIO):] if loc.startswith(SITIO + "/") else None
        arch = Path(raiz) / (u.lstrip("/") + ("index.html" if u.endswith("/") else "")) if u else None
        if not arch or not arch.is_file():
            errores.append(f"sitemap.xml: {loc} no es una página de este sitio (daría 404)")
        elif sin_indexar(arch.read_text(encoding="utf-8")):
            errores.append(f"sitemap.xml: {loc} tiene noindex")
    return errores


def revisar(raiz=RAIZ, paginas=PAGINAS):
    raiz = Path(raiz)
    errores = []
    perm = cargar_permitidos(raiz)
    cat = leer_cat(raiz)
    for p in paginas:
        src = (raiz / p).read_text(encoding="utf-8")
        if not re.search(r'<html[^>]*\blang="es"', src):
            errores.append(f"{p}: falta lang=\"es\"")
        for m in re.finditer(r'<a\b[^>]*data-idioma="en"[^>]*>', src):
            if f'href="{url_en(p)}"' not in m.group(0):
                errores.append(f"{p}: el selector no lleva a {url_en(p)}")
        if src.count('data-idioma="en"') != 1:
            errores.append(f"{p}: debe tener exactamente un selector de idioma (data-idioma=\"en\")")
        for lang in ("es", "en"):
            alt = f'rel="alternate" hreflang="{lang}" href="{SITIO}{url_es(p) if lang == "es" else url_en(p)}"'
            if alt not in src:
                errores.append(f"{p}: falta hreflang {lang}")
        if f'hreflang="x-default" href="{SITIO}{url_es(p)}"' not in src:
            errores.append(f"{p}: falta hreflang x-default")
        if mal := canonica_mal(src, url_es(p)):
            errores.append(f"{p}: {mal}")
        if not re.search(r'src="/idioma\.js(\?v=\w+)?"', src):
            errores.append(f"{p}: falta /idioma.js")
        for tipo, t in problemas_pagina(src, "es", perm):
            errores.append(f"{p}: {tipo}: {t[:80]!r}")
        # versión en inglés
        out, faltan = construir(p, raiz, cat)
        for f in faltan:
            errores.append(f"{p}: falta el par en inglés de {f[:80]!r}")
        ruta_en = raiz / "en" / p
        if not ruta_en.exists():
            errores.append(f"en/{p}: no existe (corre build)")
        elif ruta_en.read_text(encoding="utf-8") != out:
            errores.append(f"en/{p}: no coincide con lo que genera el catálogo (corre build; nunca se edita a mano)")
        for ruta in re.findall(r'<(?:script|img|source)\b[^>]*\bsrc="([^"]+)"|<link\b[^>]*\bhref="([^"]+)"', out):
            ruta = ruta[0] or ruta[1]
            arch = re.split(r"[?#]", ruta)[0]
            if re.search(r"\.(js|css|png|jpe?g|svg|webp|gif|ico|json)$", arch) and not re.match(r"(https?:|data:|//)", ruta) and not (raiz / arch.lstrip("/")).exists():
                errores.append(f"en/{p}: la ruta {ruta!r} no existe (rutas relativas rotas desde /en/)")
        if not faltan:
            if 'lang="en"' not in out.split("</head>")[0] or 'data-idioma="es"' not in out:
                errores.append(f"en/{p}: falta lang=\"en\" o el selector de español")
            for tipo, t in problemas_pagina(out, "en", perm):
                errores.append(f"en/{p}: {tipo}: {t[:80]!r}")
            if mal := canonica_mal(out, url_en(p)):
                errores.append(f"en/{p}: {mal}")
    if paginas == PAGINAS:   # el sitio entero (las pruebas con un sitio parcial llaman a revisar_sitemap aparte)
        errores += revisar_sitemap(raiz)
    # catálogo
    comp = set(json.loads((raiz / "ops/i18n/permitidos.json").read_text(encoding="utf-8")).get("compartidas", [])) if (raiz / "ops/i18n/permitidos.json").exists() else set()
    for k, v in cat.items():
        if marcadores(v["es"]) != marcadores(v.get("en", "")):
            errores.append(f"catálogo {k}: los marcadores {{..}} del par no coinciden")
        if not anidado_ok(v.get("en", "")):
            errores.append(f"catálogo {k}: los marcadores {{{{n}}}} del inglés no abren y cierran en orden")
        if v.get("tipo") in ("js", "ld", "mixto") and re.findall(r"</?[a-zA-Z][^>]*>", v["es"]) != re.findall(r"</?[a-zA-Z][^>]*>", v.get("en", "")):
            errores.append(f"catálogo {k}: las etiquetas HTML del inglés no son las del español: {v.get('en', '')[:70]!r}")
        if v["es"] == v.get("en") and parece_es(v["es"], perm, False):
            errores.append(f"catálogo {k}: sin traducir (el inglés es igual al español): {v['es'][:70]!r}")
        if v["es"] != v.get("en"):
            res = residuo(v["es"], v["en"], perm, comp)
            if res:
                errores.append(f"catálogo {k}: palabras en español que quedaron en el inglés ({', '.join(res)}): {v['en'][:70]!r}")
    # zonas bloqueadas: mismo esqueleto en las dos versiones
    if "index.html" in paginas and (raiz / "en/index.html").exists():
        a = esqueleto_zonas((raiz / "index.html").read_text(encoding="utf-8"))
        b = esqueleto_zonas((raiz / "en/index.html").read_text(encoding="utf-8"))
        for z in a:
            if a[z] is None or a[z] != b.get(z):
                errores.append(f"zona bloqueada {z}: la versión en inglés cambia algo más que el texto")
    return errores


# ---------------------------------------------------------------- órdenes
def cmd_build(raiz=RAIZ, paginas=PAGINAS):
    cat = leer_cat(raiz)
    falta = 0
    for p in paginas:
        out, faltan = construir(p, raiz, cat)
        falta += len(faltan)
        if faltan:
            continue
        d = Path(raiz) / "en" / p
        d.parent.mkdir(parents=True, exist_ok=True)
        d.write_text(out, encoding="utf-8")
    cmd_sitemap(raiz)
    print("BUILD_OK" if not falta else f"BUILD_INCOMPLETO: faltan {falta} pares (corre traducir)")
    return 0 if not falta else 1


def cmd_sitemap(raiz=RAIZ):
    filas = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for p in SITEMAP_PAGINAS:
        for lang, u in (("es", url_es(p)), ("en", url_en(p))):
            filas.append("  <url>\n    <loc>%s%s</loc>\n    <xhtml:link rel=\"alternate\" hreflang=\"es\" href=\"%s%s\"/>\n"
                         "    <xhtml:link rel=\"alternate\" hreflang=\"en\" href=\"%s%s\"/>\n    <xhtml:link rel=\"alternate\" hreflang=\"x-default\" href=\"%s%s\"/>\n"
                         "    <lastmod>2026-12-02</lastmod>\n    <priority>%s</priority>\n  </url>"
                         % (SITIO, u, SITIO, url_es(p), SITIO, url_en(p), SITIO, url_es(p), "1.0" if p == "index.html" else "0.3"))
    filas.append("</urlset>")
    (Path(raiz) / "sitemap.xml").write_text("\n".join(filas) + "\n", encoding="utf-8")


def cmd_check(raiz=RAIZ):
    err = revisar(raiz)
    print("I18N_OK" if not err else "I18N_FALLA\n" + "\n".join("  - " + e for e in err[:300]) + (f"\n  ... y {len(err) - 300} más" if len(err) > 300 else ""))
    return 1 if err else 0


GLOSARIO = """Glosario obligatorio (español -> inglés): Inntuitivo -> Inntuitivo (nunca se traduce); Probar gratis -> Try it free; Activar mi agente -> Activate my agent;
Ver demo -> See demo; créditos -> credits; 1 crédito = 1 lead completo -> 1 credit = 1 complete lead; lead -> lead; quien decide / decisor -> decision-maker;
Borrar mis datos -> Delete my data; tu agente / SDR con IA -> your agent / AI SDR; Tu semana -> Your week; tuteo -> tono cercano con "you".
Nombres propios que no se traducen: Inntuitivo, Houston, PayPal, Stripe, Apollo, Lusha, Hunter, Explee, Clay, Grok, Microsoft 365, Google, Gmail, WhatsApp, Mercately, LinkedIn, Bouncer."""

SISTEMA = ("You are a professional Spanish-to-English translator for a B2B SaaS landing page (Inntuitivo, an AI SDR agent for Latin American companies). "
           "Translate faithfully, in a warm, direct, professional tone (second person 'you'). Keep every marker like {{0}}, {{/0}}, {{1/}} and {name} exactly as is, "
           "in a position that keeps the English grammatical; keep HTML entities (&amp; &nbsp; ...), emojis, numbers, currency and URLs unchanged. "
           "Legal text must stay precise. Output only the JSON object requested, with the same keys.")


def llamar_modelo(prompt, modelo, gasto):
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run(["claude", "-p", "--model", modelo, "--output-format", "json", "--tools", "", "--no-session-persistence",
                            "--setting-sources", "", "--system-prompt", SISTEMA],
                           input=prompt, capture_output=True, text=True, cwd=d, timeout=900)
    if r.returncode != 0:
        raise RuntimeError("claude -p falló: " + r.stderr[:200])
    data = json.loads(r.stdout)
    gasto[0] += float(data.get("total_cost_usd") or 0)
    txt = data.get("result", "")
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0))


def cmd_traducir(tope=3.0, raiz=RAIZ, llamar=llamar_modelo, paginas=PAGINAS):
    cat = leer_cat(raiz)
    todo = sacar_todo(raiz, paginas)
    falta = {k: v for k, v in todo.items() if not cat.get(k, {}).get("en")}
    if not falta:
        print("TRADUCIR: nada nuevo (la memoria cubre todo)")
        return 0
    perm = cargar_permitidos(raiz)
    for k in list(falta):  # nombres propios, cifras y símbolos: igual en los dos idiomas, sin gastar
        es, tipo = falta[k]
        if not LETRA.search(sin_permitidos(es, perm, False)):
            cat[k] = {"es": es, "en": es, "tipo": tipo}
            del falta[k]
    gasto = [0.0]
    lotes, cur, n = [], [], 0
    for k, (es, tipo) in sorted(falta.items()):
        cur.append((k, es, tipo))
        n += len(es)
        if n > 5000 or len(cur) >= 30:
            lotes.append(cur)
            cur, n = [], 0
    if cur:
        lotes.append(cur)

    def traducir_lote(lote):
        if gasto[0] >= tope:
            return None
        pedido = {k: es for k, es, _ in lote}
        for intento in range(3):
            try:
                a = llamar(GLOSARIO + "\n\nTraduce al inglés cada valor de este JSON y devuelve el mismo JSON:\n" + json.dumps(pedido, ensure_ascii=False), "sonnet", gasto)
                rev = llamar(GLOSARIO + "\n\nRevisa fidelidad y tono de estas traducciones. Devuelve el mismo JSON con la versión final de cada clave "
                             "(corrige solo lo necesario; conserva todos los marcadores):\n" +
                             json.dumps({k: {"es": pedido[k], "en": a.get(k, "")} for k in pedido}, ensure_ascii=False), "sonnet", gasto)
                nuevo = {}
                for k in pedido:
                    v = rev.get(k)
                    v = v.get("en") if isinstance(v, dict) else v
                    def bueno(x):
                        return (isinstance(x, str) and x.strip() and marcadores(x) == marcadores(pedido[k]) and anidado_ok(x)
                                and re.findall(r"</?[a-zA-Z][^>]*>", x) == re.findall(r"</?[a-zA-Z][^>]*>", pedido[k]))
                    if not bueno(v):
                        v = a.get(k)
                    if not bueno(v):
                        raise ValueError("marcadores o etiquetas distintos en " + k)
                    nuevo[k] = norm(v)
                return nuevo
            except Exception as e:
                print(f"  reintento {intento + 1}: {str(e)[:100]}", file=sys.stderr)
        return False

    from concurrent.futures import ThreadPoolExecutor
    hechos, fallo = 0, False
    with ThreadPoolExecutor(max_workers=4) as ex:
        for lote, ok in zip(lotes, ex.map(traducir_lote, lotes)):
            if ok is None:
                continue
            if ok is False:
                fallo = True
                continue
            for k, es, tipo in lote:
                cat[k] = {"es": es, "en": ok[k], "tipo": tipo}
            hechos += len(lote)
            escribir_cat(cat, raiz)
            print(f"  lote listo ({hechos}/{len(falta)}), gasto ${gasto[0]:.3f}", flush=True)
    escribir_cat(cat, raiz)
    pend = len(falta) - hechos
    if fallo:
        print("TRADUCIR_FALLA: un lote no se pudo traducir tras 3 intentos; no se publica nada sin par (se reintenta en la próxima corrida)")
    elif pend:
        print(f"TRADUCIR: tope de ${tope:.2f} alcanzado; faltan {pend} textos (se retoma en la próxima corrida)")
    print(f"TRADUCIR: {hechos} textos, gasto del plan de Claude Code ${gasto[0]:.3f} (tope ${tope:.2f})")
    return 0 if not pend else 1


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] == "build":
        return cmd_build()
    if argv[1] == "check":
        return cmd_check()
    if argv[1] == "sitemap":
        cmd_sitemap()
        return 0
    if argv[1] == "vivo":  # vivo <carpeta>: páginas publicadas bajadas como es-<página> y en-<página>; sin Spanglish, con lang, selector y hreflang
        carpeta, perm, err = Path(argv[2]), cargar_permitidos(RAIZ), []
        n_paginas = len(list(carpeta.glob("*.html")))
        if n_paginas < 2:   # una carpeta vacía o con una sola página no prueba nada
            err.append(f"la carpeta trae {n_paginas} página(s) bajadas; se esperaban las de los dos idiomas")
        for f in sorted(carpeta.glob("*.html")):
            lang, src = f.name[:2], f.read_text(encoding="utf-8")
            if f'<html lang="{lang}"' not in src and f'<html  lang="{lang}"' not in src and not re.search(rf'<html[^>]*\blang="{lang}"', src):
                err.append(f"{f.name}: lang incorrecto")
            if src.count('data-idioma="') != 1:
                err.append(f"{f.name}: falta el selector de idioma")
            if any(f'hreflang="{h}"' not in src for h in ("en", "es", "x-default")):
                err.append(f"{f.name}: faltan los hreflang")
            pag = f.name[3:]
            if mal := canonica_mal(src, url_es(pag) if lang == "es" else url_en(pag)):
                err.append(f"{f.name}: {mal}")
            err += [f"{f.name}: {m}: {t[:70]!r}" for m, t in problemas_pagina(src, lang, perm)]
        print("I18N_VIVO_OK" if not err else "I18N_VIVO_FALLA\n" + "\n".join("  - " + e for e in err[:100]))
        return 1 if err else 0
    if argv[1] == "traducir":
        tope = float(argv[argv.index("--tope") + 1]) if "--tope" in argv else float(os.environ.get("I18N_TOPE_USD", "3"))
        return cmd_traducir(tope)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
