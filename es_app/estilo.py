"""Estilo visual: reutiliza el CSS de las páginas originales (assets/*.css)."""
import base64
from functools import lru_cache
from html import escape as e

import streamlit as st

from .config import ASSETS

FUENTES = {
    "personaje": "@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;700&family=Inter:wght@300;400;500;600&display=swap');",
    "index": "@import url('https://fonts.bunny.net/css?family=cormorant-garamond:300,400,500,600&display=swap');",
}


@lru_cache
def data_uri(nombre):
    return "data:image/png;base64," + base64.b64encode((ASSETS / nombre).read_bytes()).decode()


def aplicar(pagina):
    css = "".join((ASSETS / f).read_text(encoding="utf-8")
                  for f in (f"{pagina}.css", "base.css", f"st_{pagina}.css"))
    st.html(f"<style>{FUENTES[pagina]}\n{css}</style>")


def html(texto):
    """Todo texto variable que llegue aquí debe pasar antes por e()."""
    st.html(texto)
