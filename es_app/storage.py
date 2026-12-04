"""Personajes guardados en el navegador de cada visitante (localStorage)."""
import streamlit as st

from .universo import limpiar

_JS = """
export default function({ data, setStateValue }) {
  const KEY = 'es_personajes';
  try {
    if (data === null || data.lista === null) {
      const v = JSON.parse(localStorage.getItem(KEY) || '[]');
      setStateValue('leido', Array.isArray(v) ? v : []);
    } else {
      localStorage.setItem(KEY, JSON.stringify(data.lista));
    }
  } catch (e) {
    setStateValue('error', true);
  }
}
"""
_componente = st.components.v2.component("es_local_storage", js=_JS)


def _validar(crudos):
    salida = []
    for n, c in enumerate(crudos or []):
        if isinstance(c, dict):
            salida.append({**limpiar(c), "id": str(c.get("id") or n)[:40]})
    return salida


def sincronizar():
    """Se llama en cada ejecución: lee una vez y después escribe los cambios."""
    ss = st.session_state
    res = _componente(key="almacen", data={"lista": ss.get("guardados")},
                      on_leido_change=lambda: None, on_error_change=lambda: None)
    if getattr(res, "error", None):
        st.warning("El navegador no permite guardar (almacenamiento lleno o bloqueado). "
                   "Descarga una copia desde «Mis personajes».")
    if "guardados" not in ss and getattr(res, "leido", None) is not None:
        ss.guardados = _validar(res.leido)
        st.rerun()


def listo():
    return "guardados" in st.session_state


validar_lista = _validar
