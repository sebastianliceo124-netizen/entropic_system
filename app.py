"""Entropic System — ejecutar con:  streamlit run app.py"""
import streamlit as st

from es_app import config, storage

st.set_page_config(page_title="Entropic System", page_icon="✦", layout="wide")
pagina = st.navigation([
    st.Page("views/inicio.py", title="Inicio", default=True),
    st.Page("views/personaje.py", title="Personaje"),
], position="hidden")
storage.sincronizar()
pagina.run()
