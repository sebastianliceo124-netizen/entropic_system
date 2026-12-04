"""Ficha en PDF con texto real (seleccionable), no una captura de pantalla."""
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import ASSETS
from .universo import AURAS, FAMILIAS, buscar, filas_ficha, foto_bytes

TINTA = colors.HexColor("#11231b")
BRONCE = colors.HexColor("#8a5a22")
titulo = ParagraphStyle("t", fontName="Times-Bold", fontSize=22, leading=26, textColor=TINTA)
clave = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=9, leading=13, textColor=BRONCE)
valor = ParagraphStyle("v", fontName="Helvetica", fontSize=10, leading=14, textColor=TINTA)


def _p(texto, estilo):
    # Las fuentes estándar del PDF no tienen emojis ni alfabetos no latinos.
    texto = texto.encode("cp1252", "replace").decode("cp1252")
    return Paragraph(escape(texto).replace("\n", "<br/>"), estilo)


def _imagen(origen, ancho, alto):
    return Image(origen, width=ancho, height=alto, kind="proportional")


def crear_pdf(pj) -> bytes:
    salida = io.BytesIO()
    doc = SimpleDocTemplate(salida, pagesize=A4, leftMargin=40, rightMargin=40,
                            topMargin=40, bottomMargin=40,
                            title=f"Ficha — {pj['name']}", author="Entropic System")
    retrato = _imagen(io.BytesIO(foto_bytes(pj["photo"])), 100, 120) if pj["photo"] else ""
    cabecera = Table([[[_p("ÁNIMUS REGISTRY · FICHA DE PERSONAJE", clave), Spacer(1, 6),
                        _p(pj["name"] or "Sin nombre", titulo)], retrato]], colWidths=[400, 115])
    cabecera.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))

    insignias = []
    for lista, prefijo, ident in ((FAMILIAS, "familia", pj["familia"]),
                                  (AURAS, "aura", pj["aura1"]), (AURAS, "aura", pj["aura2"])):
        if buscar(lista, ident):
            insignias.append(_imagen(str(ASSETS / f"{prefijo}_{ident}.png"), 34, 44))

    # Los textos muy largos se parten en varias filas para poder saltar de página.
    filas = []
    for k, v in filas_ficha(pj):
        trozos = [v[i:i + 900] for i in range(0, len(v), 900)] or [""]
        for n, trozo in enumerate(trozos):
            filas.append([_p(k if n == 0 else "", clave), _p(trozo, valor)])
    tabla = Table(filas, colWidths=[110, 405], splitInRow=1)
    tabla.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c9c4b8")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4ecdf")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))

    partes = [cabecera, Spacer(1, 14), tabla]
    if insignias:
        fila = Table([insignias], colWidths=[48] * len(insignias), hAlign="LEFT")
        # Fondo oscuro: las insignias son blancas.
        fila.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TINTA)]))
        partes += [Spacer(1, 14), fila]
    if pj["invocacionFoto"]:
        partes += [Spacer(1, 14), _p("INVOCACIÓN", clave), Spacer(1, 6),
                   _imagen(io.BytesIO(foto_bytes(pj["invocacionFoto"])), 200, 200)]
    doc.build(partes)
    return salida.getvalue()
