"""Datos del universo y lógica del personaje (sin interfaz)."""
import base64
import io
import json
import random

from PIL import Image, ImageOps

from .config import DATA

_U = json.loads((DATA / "universo.json").read_text(encoding="utf-8"))
FACCIONES = _U["facciones"]
RAZAS = _U["razas"]
TIPOS = _U["tipos_invocacion"]
FAMILIAS = _U["familias"]
AURAS = _U["auras"]
DIOSES = _U["dioses"]
NOMBRES = _U["nombres"]

TEXTOS = {"name": 40, "trasfondo": 5000, "apariencia": 3000, "habilidad": 3000, "invocacion": 1500}
FOTOS = ("photo", "invocacionFoto")
ELECCIONES = {"faccion": FACCIONES, "race": RAZAS, "tipoInvocacion": TIPOS,
              "familia": FAMILIAS, "dios": DIOSES, "aura1": AURAS, "aura2": AURAS}


def buscar(lista, ident):
    return next((x for x in lista if x["id"] == ident), None)


def nuevo():
    pj = {k: "" for k in TEXTOS}
    pj.update({k: None for k in (*ELECCIONES, *FOTOS, "subrace")})
    return pj


def limpiar(crudo):
    """Convierte datos no fiables (navegador o archivo importado) en un personaje válido."""
    pj = nuevo()
    if not isinstance(crudo, dict):
        return pj
    for k, maximo in TEXTOS.items():
        if isinstance(crudo.get(k), str):
            pj[k] = crudo[k][:maximo]
    for k, lista in ELECCIONES.items():
        if buscar(lista, crudo.get(k)):
            pj[k] = crudo[k]
    raza = buscar(RAZAS, pj["race"])
    if raza and buscar(raza.get("subraces", []), crudo.get("subrace")):
        pj["subrace"] = crudo["subrace"]
    if pj["aura2"] == pj["aura1"]:
        pj["aura2"] = None
    for k in FOTOS:
        pj[k] = _foto_valida(crudo.get(k))
    return pj


def _foto_valida(texto):
    if not isinstance(texto, str) or len(texto) > 3_000_000:
        return None
    try:
        return comprimir_foto(base64.b64decode(texto.split(",", 1)[-1]))
    except Exception:
        return None


def comprimir_foto(datos: bytes, lado=480) -> str:
    """Reduce la imagen para que quepa en el navegador; devuelve un data URI JPEG."""
    img = Image.open(io.BytesIO(datos))
    img = ImageOps.exif_transpose(img).convert("RGBA")
    img.thumbnail((lado, lado))
    fondo = Image.new("RGB", img.size, (17, 35, 27))
    fondo.paste(img, mask=img.getchannel("A"))
    salida = io.BytesIO()
    fondo.save(salida, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(salida.getvalue()).decode()


def foto_bytes(uri):
    return base64.b64decode(uri.split(",", 1)[1]) if uri else None


def nombre_aleatorio():
    uno = lambda: random.choice(random.choice(NOMBRES))
    return uno() if random.random() < 0.3 else f"{uno()} {uno()}"


def etiqueta_raza(pj):
    raza = buscar(RAZAS, pj["race"])
    if not raza:
        return ""
    sub = buscar(raza.get("subraces", []), pj["subrace"])
    return f"{raza['name']} — {sub['name']}" if sub else raza["name"]


def advertencia(familia_id, dios_id):
    """Aviso si la familia choca con el dios elegido; None si no hay conflicto."""
    f, d = buscar(FAMILIAS, familia_id), buscar(DIOSES, dios_id)
    if not f or not d:
        return None
    if d["id"] in f.get("rechaza", []):
        return f"La familia {f['name']} rechaza o discrimina a los creyentes de {d['name']}."
    if d["id"] in f.get("recelo", []):
        return f"La familia {f['name']} no ve con buenos ojos, o ve como algo raro, creer en {d['name']}."
    return None


def faltantes(pj):
    raza = buscar(RAZAS, pj["race"])
    f = []
    if not pj["name"].strip():
        f.append("nombre")
    if not raza:
        f.append("especie")
    elif raza.get("subraces") and not pj["subrace"]:
        f.append("variante de la especie")
    if not pj["aura1"]:
        f.append("tipo de invocador")
    return f


def filas_ficha(pj):
    fac = buscar(FACCIONES, pj["faccion"])
    fam = buscar(FAMILIAS, pj["familia"])
    tipo = buscar(TIPOS, pj["tipoInvocacion"])
    a1, a2 = buscar(AURAS, pj["aura1"]), buscar(AURAS, pj["aura2"])
    aura = lambda a: f"{a['name']} — {a['subtitle']}" if a else ""
    dios = buscar(DIOSES, pj["dios"])
    faccion = (f"{fac['name']} — {fac['agent']}" if fac["agent"] else fac["name"]) if fac else ""
    return [
        ("Nombre", pj["name"] or "Sin nombre"),
        ("Especie", etiqueta_raza(pj) or "—"),
        ("Familia", fam["name"] if fam else "Sin familia asignada"),
        ("Facción", faccion or "Sin ministerio asignado"),
        ("Dios", f"{dios['name']} — {dios['subtitle']}" if dios else "Sin dios elegido"),
        ("Invocación", pj["invocacion"].strip() or "Sin especificar"),
        ("Tipo", f"{tipo['name']}. {tipo['consequence']}" if tipo else "Sin especificar"),
        ("Apariencia", pj["apariencia"].strip() or "Sin especificar"),
        ("Aura primaria", aura(a1) or "—"),
        ("Aura secundaria", aura(a2) or "Sin tipo secundario"),
        ("Trasfondo", pj["trasfondo"].strip() or "Sin especificar"),
        ("Habilidad", pj["habilidad"].strip() or "Sin especificar"),
        ("Riesgo mental", " · ".join(a["risk"] for a in (a1, a2) if a) or "—"),
    ]


def aleatorio(pj, clave):
    if clave == "aura":
        a, b = random.sample(AURAS, 2)
        pj["aura1"], pj["aura2"] = a["id"], b["id"] if random.random() < 0.5 else None
        return
    elegido = random.choice(ELECCIONES[clave])
    pj[clave] = elegido["id"]
    if clave == "race":
        subs = elegido.get("subraces")
        pj["subrace"] = random.choice(subs)["id"] if subs else None
