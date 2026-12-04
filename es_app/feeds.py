"""Wattpad y YouTube. Se piden desde el servidor: ya no hacen falta proxies CORS."""
import json
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import requests
import streamlit as st

from .config import CAPITULOS_MANUAL, DATA, WATTPAD_URL, WATTPAD_USER, YT_CHANNEL

CABECERAS = {"User-Agent": "Mozilla/5.0 (compatible; EntropicSystem/1.0)"}
ARCHIVO_CAPS = DATA / "capitulos.json"
RESPALDO = [{
    "id": 411301750,
    "title": "Entropic System Vol. 0: Animus",
    "cover": "https://img.wattpad.com/cover/411301750-256-k736647.jpg",
    "description": "Por casi 10 mil años el Imperio de la humanidad, el Animus, ha prevalecido como un imperio perfecto, una utopía imposible entre las estrellas...",
    "numParts": 5,
    "completed": False,
    "url": "https://www.wattpad.com/story/411301750-entropic-system-vol-0-animus",
}]


def url_segura(url, defecto=WATTPAD_URL):
    return url if isinstance(url, str) and urlparse(url).scheme == "https" else defecto


def _get(url, **params):
    r = requests.get(url, params=params, headers=CABECERAS, timeout=8)
    r.raise_for_status()
    return r


# st.cache_data no guarda excepciones: un fallo se reintenta en la siguiente visita.
@st.cache_data(ttl=300, show_spinner=False)
def _novelas():
    campos = "stories(id,title,cover,description,numParts,url,completed,readCount,voteCount,lastPublishedPart)"
    datos = _get(f"https://www.wattpad.com/api/v3/users/{WATTPAD_USER}/stories",
                 fields=campos, limit=20).json()
    if not datos.get("stories"):
        raise ValueError("sin novelas")
    return sorted(datos["stories"],
                  key=lambda s: (s.get("lastPublishedPart") or {}).get("createDate", ""),
                  reverse=True)


def novelas():
    """Devuelve (lista, es_respaldo)."""
    try:
        return _novelas(), False
    except (requests.RequestException, ValueError, AttributeError):
        return RESPALDO, True


@st.cache_data(ttl=300, show_spinner=False)
def _capitulos(story_id):
    datos = _get(f"https://www.wattpad.com/api/v3/stories/{int(story_id)}",
                 fields="parts(id,title,url)").json()
    if not datos.get("parts"):
        raise ValueError("sin capítulos")
    return datos["parts"]


def capitulos(story_id):
    try:
        return _capitulos(story_id)
    except (requests.RequestException, ValueError, AttributeError):
        return []


@st.cache_data(ttl=600, show_spinner=False)
def _videos():
    xml = _get("https://www.youtube.com/feeds/videos.xml", channel_id=YT_CHANNEL).content
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    lista = [{"id": e.findtext("yt:videoId", "", ns), "title": e.findtext("a:title", "", ns),
              "published": e.findtext("a:published", "", ns)[:10]}
             for e in ET.fromstring(xml).findall("a:entry", ns)]
    if not lista:
        raise ValueError("sin vídeos")
    return lista


def videos():
    try:
        return _videos()
    except (requests.RequestException, ValueError, ET.ParseError):
        return []


def leer_caps() -> dict:
    try:
        guardado = json.loads(ARCHIVO_CAPS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        guardado = {}
    return {**CAPITULOS_MANUAL, **guardado}


def guardar_cap(story_id, numero):
    """numero=None quita el valor manual. Se aplica a todos los visitantes."""
    try:
        guardado = json.loads(ARCHIVO_CAPS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        guardado = {}
    if numero is None:
        guardado.pop(str(story_id), None)
    else:
        guardado[str(story_id)] = int(numero)
    ARCHIVO_CAPS.write_text(json.dumps(guardado), encoding="utf-8")
