#!/usr/bin/env python3
"""11-dic-2026 (parte 7): agrega al catálogo de ops/i18n el par es->en de los dos párrafos legales que lleva el texto de la prueba que envía, y regenera en/ con la propia herramienta (i18n.py build).
Sin esto, `i18n.py check` (y el pre-commit de la landing) fallarían por «falta el par en inglés» y en/ no se podría tocar a mano. Sin modelo, sin gasto: el inglés sale de la traducción ya aprobada del párrafo
anterior (la que está en el catálogo) más el texto en inglés que sirve el motor. Idempotente. Uso: python3 legal-prueba-catalogo.py nuevo.json [raíz]   -> imprime «pares=N» (los agregados)."""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "ops" / "i18n"))
import i18n  # noqa: E402

VIEJA_ES, VIEJA_EN = "Durante la prueba no se envía ningún correo.", "No emails are sent during the trial."
PAGINAS = {"terminos.html": ("terminos_es", "terminos_en"), "privacidad.html": ("privacidad_es", "privacidad_en")}


def esc(t: str) -> str:
    return t.replace("&", "&amp;")


def main() -> int:
    d = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cat, nuevos = i18n.leer_cat(RAIZ), 0
    for pag, (ke, kn) in PAGINAS.items():
        _, faltan = i18n.construir(pag, RAIZ, cat)
        for n in faltan:
            m = re.search(r"\{\{(\d+)\}\}" + re.escape(esc(d[ke])) + r"\{\{/\1\}\}", n)
            if not m:
                continue      # algo que no es de este texto: lo dirá `i18n.py check`
            i = m.group(1)
            marca_en = "{{%s}}%s{{/%s}}" % (i, esc(d[kn]), i)
            if pag == "terminos.html":
                viejo = n[:m.start()] + VIEJA_ES + n[m.end():]      # el párrafo como estaba aprobado, con su traducción en el catálogo
                base = cat.get(i18n.clave(viejo))
                if not base or VIEJA_EN not in base["en"]:
                    print(f"FALLA: no hay traducción previa del párrafo de {pag} con la frase vieja", file=sys.stderr)
                    return 1
                en = base["en"].replace(VIEJA_EN, marca_en)
            else:
                viejo = n[:m.start()].rstrip() + n[m.end():]
                base = cat.get(i18n.clave(viejo))
                if not base:
                    print(f"FALLA: no hay traducción previa del párrafo de {pag}", file=sys.stderr)
                    return 1
                en = base["en"].rstrip() + " " + marca_en
            cat[i18n.clave(n)] = {"es": n, "en": en, "tipo": base.get("tipo", "html")}
            nuevos += 1
    if nuevos:
        i18n.escribir_cat(cat, RAIZ)
    i18n.cmd_build(RAIZ)      # regenera en/ (y el sitemap) desde el catálogo; sin pares nuevos deja todo igual
    print(f"pares={nuevos}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
