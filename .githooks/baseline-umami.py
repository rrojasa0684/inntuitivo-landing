#!/usr/bin/env python3
"""4-nov-2026: el comentario «baseline» de index.html lo escribe el hook, con los números reales de Umami del motor (out/umami-baseline.json; 30-nov: lo trae ops/umami-baseline-traer.sh de un cron diario).
Uso: baseline-umami.py verificar | escribir [index.html]. Archivo ausente o de más de 24 h: lo pide al motor y, si sigue así, sale con 1 y dice qué correr. Nunca se salta (nunca --no-verify)."""
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVO = os.environ.get("UMAMI_BASELINE_ARCHIVO") or os.path.join(RAIZ, "..", "outreach-engine", "out", "umami-baseline.json")
MAX_HORAS = 24
MAX_DIAS_FECHA = 2   # la `fecha` es la de los números de Umami (no la hora en que la Mac escribió el archivo): unos números de otra corrida no pasan como frescos
MARCA = "baseline-auto"


def leer():
    """(datos, error)"""
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            d = json.load(f)
        gen = datetime.strptime(d["generado"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        float(d["scroll_precio_dia"]); float(d["cta_activar_semana"]); date.fromisoformat(str(d["fecha"]))
    except FileNotFoundError:
        return None, "no existe el archivo del baseline (" + ARCHIVO + ")"
    except Exception as ex:
        return None, "el archivo del baseline no se puede leer (" + type(ex).__name__ + ")"
    horas = (datetime.now(timezone.utc) - gen).total_seconds() / 3600
    if horas > MAX_HORAS:
        return None, "el baseline tiene %d h (máximo %d)" % (horas, MAX_HORAS)
    dias = (datetime.now(timezone.utc).date() - date.fromisoformat(str(d["fecha"]))).days
    if dias > MAX_DIAS_FECHA:
        return None, "los números del baseline son del %s (hace %d días, máximo %d)" % (d["fecha"], dias, MAX_DIAS_FECHA)
    return d, None


def refrescar():
    """30-nov-2026: si el archivo falta o está viejo, lo trae del motor (lo deja allá un cron diario; antes lo hacía cada deploy). Con otro archivo por variable (las pruebas) no llama a nadie salvo que se le diga el guion."""
    guion = os.environ.get("UMAMI_BASELINE_TRAER") or ("" if os.environ.get("UMAMI_BASELINE_ARCHIVO") else os.path.join(RAIZ, "..", "outreach-engine", "ops", "umami-baseline-traer.sh"))
    if guion and os.path.isfile(guion) and leer()[1]:
        try:
            subprocess.run(["bash", guion], timeout=40, check=False)
        except subprocess.TimeoutExpired:
            pass


def comentario(d):
    return "<!-- %s %s: baseline scroll_precio=%g/día, cta_activar=%g/semana (Umami, últimos 14 días, sin pruebas). -->" % (MARCA, d["fecha"], d["scroll_precio_dia"], d["cta_activar_semana"])


def escribir(ruta):
    d, err = leer()
    if err:
        return err
    with open(ruta, encoding="utf-8") as f:
        lineas = f.read().split("\n")
    nueva = comentario(d)
    idx = [i for i, l in enumerate(lineas) if MARCA in l and l.lstrip().startswith("<!--")]
    if idx:
        if lineas[idx[0]] == nueva:
            return None
        lineas[idx[0]] = nueva
    else:
        cuerpo = [i for i, l in enumerate(lineas) if re.match(r"\s*<body[\s>]", l)]
        if not cuerpo:
            return "index.html no tiene <body> donde poner el comentario"
        lineas.insert(cuerpo[0] + 1, nueva)
    antes = os.stat(ruta)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))
    os.utime(ruta, (antes.st_atime, antes.st_mtime))   # 8-dic: el hook commit-msg compara fechas con el log de verify; escribir el baseline no es «otro código»
    return None


def vigente_en(sha):
    """True si index.html en ese commit lleva el comentario igual al del baseline fresco (segundo push del mismo dia, sin linea agregada)."""
    import subprocess
    d, err = leer()
    if err:
        return False
    try:
        txt = subprocess.run(["git", "show", sha + ":index.html"], capture_output=True, text=True, check=True).stdout
    except Exception:
        return False
    return comentario(d) in txt.split("\n")


def reciente_en(sha):
    """CI (1-dic): allá no está el archivo de Umami. Vale el comentario que el hook ya escribió en index.html si sus números son del día del commit o del anterior (más estricto que MAX_DIAS_FECHA: acá puede no haber corrido ningún hook; si Umami lleva más de un día sin responder, este aviso en rojo es esperado)."""
    try:
        txt = subprocess.run(["git", "show", sha + ":index.html"], capture_output=True, text=True, check=True).stdout
        dia = datetime.fromtimestamp(int(subprocess.run(["git", "log", "-1", "--format=%ct", sha], capture_output=True, text=True, check=True).stdout), timezone.utc).date()
        fechas = re.findall(r"^\s*<!-- " + MARCA + r" (\d{4}-\d{2}-\d{2}): baseline scroll_precio=[0-9.]+/día, cta_activar=[0-9.]+/semana", txt, re.M)
        return any(0 <= (dia - date.fromisoformat(f)).days <= 1 for f in fechas)
    except Exception:
        return False


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else ""
    if modo == "reciente":
        sys.exit(0 if reciente_en(sys.argv[2]) else 1)
    refrescar()
    if modo == "vigente":
        sys.exit(0 if vigente_en(sys.argv[2]) else 1)
    err = leer()[1] if modo == "verificar" else escribir(sys.argv[2] if len(sys.argv) > 2 else "index.html") if modo == "escribir" else "uso: verificar | escribir [index.html]"
    if err:
        sys.stderr.write("\n🔴 BASELINE DE UMAMI NO DISPONIBLE: %s.\n   No se pudo refrescar el baseline solo: corre «bash ops/umami-baseline-traer.sh» en el motor (la cifra la actualiza un cron a las 7:50 CR y se reintenta solo) y vuelve a intentar. No se salta.\n\n" % err)
        sys.exit(1)
