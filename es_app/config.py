"""Único sitio que hay que tocar para cambiar cuentas y enlaces."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

WATTPAD_USER = "Entropic_System"
YT_CHANNEL = "UC-QRUrJFlu_DG_hV9qgSUzw"
YT_URL = "https://www.youtube.com/@EntropicSystemOficial"
WATTPAD_URL = f"https://www.wattpad.com/user/{WATTPAD_USER}"
PATREON = "https://www.patreon.com/EntropicSystem"
INSTAGRAM = "https://www.instagram.com/entropic_system_oficial/"

MAX_INVITADO = 3
# Capítulos fijados a mano de forma permanente: {"ID_NOVELA": NUMERO}
CAPITULOS_MANUAL: dict[str, int] = {}
