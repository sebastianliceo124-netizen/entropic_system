"""Acceso de administrador, comprobado en el servidor contra st.secrets."""
import hmac
import time

import streamlit as st


@st.cache_resource
def _intentos():
    return {"fallos": 0, "bloqueo": 0.0}  # compartido: recargar la página no lo reinicia


def activo():
    return st.session_state.get("admin_hasta", 0) > time.time()


def _clave():
    try:
        return str(st.secrets["admin_password"])
    except Exception:
        return ""


@st.dialog("Acceso de administrador")
def panel_acceso():
        if activo():
            st.success("Sesión activa")
            if st.button("Cerrar sesión", key="salir"):
                st.session_state.pop("admin_hasta", None)
                st.rerun()
            return
        if not _clave():
            st.caption("Define `admin_password` en los secrets para activar el acceso.")
            return
        with st.form("login", clear_on_submit=True):
            pw = st.text_input("Contraseña", type="password")
            enviar = st.form_submit_button("Entrar")
        if enviar:
            reg = _intentos()
            if time.time() < reg["bloqueo"]:
                st.error("Demasiados intentos. Espera un momento.")
            elif hmac.compare_digest(pw.encode(), _clave().encode()):
                reg["fallos"] = 0
                st.session_state.admin_hasta = time.time() + 12 * 3600
                st.rerun()
            else:
                reg["fallos"] += 1
                if reg["fallos"] >= 5:
                    reg.update(fallos=0, bloqueo=time.time() + 30)
                st.error("Contraseña incorrecta.")
