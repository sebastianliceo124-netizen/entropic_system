from urllib.parse import quote

import streamlit as st

from es_app import admin, config, estilo, feeds
from es_app.estilo import e, html

estilo.aplicar("index")
logo = estilo.data_uri("logo.png")

with st.container(key="nav", horizontal=True, vertical_alignment="center", gap="medium"):
    st.html(f'<img class="es-navlogo" src="{logo}" alt="Entropic System">', width="content")
    st.html('<div class="es-links"><a href="#novelas">Novelas</a><a href="#videos">Videos</a></div>', width=170)
    st.page_link("views/personaje.py", label="Personaje", width="content")
    st.space("stretch")
    q = st.text_input("Buscar", placeholder="Buscar en el canal...", label_visibility="collapsed", width=200)
    if st.button("Admin ✓" if admin.activo() else "Admin", key="admin_btn"):
        admin.panel_acceso()
if q.strip():
    st.link_button(f"Ver «{q.strip()[:60]}» en YouTube", f"{config.YT_URL}/search?query={quote(q.strip())}")

html(f"""<div class="hero"><p class="hero-eyebrow">Canal oficial</p>
<img class="hero-logo" src="{logo}" alt="Sistema Entrópico">
<p>Un universo de ciencia ficción y fantasía. Imperio de la humanidad, furros, política ficticia,
conflictos y un inevitable camino hacia el fin de los tiempos.</p>
<div class="hero-tags"><span class="tag jade">Ciencia Ficción</span><span class="tag bronze">Fantasía</span>
<span class="tag">Novelas</span><span class="tag">Universo compartido</span></div></div>""")


def encabezado(ancla, titulo, cuenta=""):
    html(f'<div class="section-header" id="{ancla}"><span class="section-title">{titulo}</span>'
         f'<span class="section-line"></span><span class="section-count">{e(cuenta)}</span></div>')


@st.dialog(" ")
def ver_capitulos(novela, total):
    base = feeds.url_segura(novela.get("url"))
    html(f'<div class="es-panel"><div class="panel-header">'
         f'<img class="panel-cover" src="{e(feeds.url_segura(novela.get("cover")))}" alt="">'
         f'<div class="panel-info"><div class="panel-title">{e(novela["title"])}</div>'
         f'<div class="panel-desc">{e(novela.get("description") or "")}</div></div></div></div>')
    with st.spinner("Cargando capítulos..."):
        partes = feeds.capitulos(novela["id"])
    if partes:
        if isinstance(total, int):
            partes = partes[:total] + [{"title": f"Capítulo {i}", "url": base}
                                       for i in range(len(partes) + 1, total + 1)]
        html("".join(
            f'<a class="es-cap" target="_blank" rel="noopener" href="{e(feeds.url_segura(p.get("url"), base))}">'
            f'<span class="chapter-num">{i:02d}</span><span class="chapter-name">{e(p.get("title", "Capítulo"))}</span></a>'
            for i, p in enumerate(partes, 1)))
    else:
        st.caption("No se pudieron cargar los capítulos automáticamente.")
    st.link_button("Abrir en Wattpad →", base, type="primary", width="stretch")


@st.dialog(" ", width="large")
def ver_video(v):
    st.video(f"https://www.youtube.com/watch?v={v['id']}", autoplay=True)
    html(f'<div class="modal-title">{e(v["title"])}</div><div class="modal-date">{e(v["published"])}</div>')


with st.container(key="cuerpo"):
    principal, lateral = st.columns([4, 1], gap="medium")

with principal:
    lista, es_respaldo = feeds.novelas()
    caps = feeds.leer_caps()
    encabezado("novelas", "Novelas",
               f"{len(lista)} novela{'s' if len(lista) != 1 else ''}" + (" · datos de respaldo" if es_respaldo else ""))
    with st.container(horizontal=True, gap="medium"):
        for i, n in enumerate(lista):
            total = caps.get(str(n["id"]), n.get("numParts"))
            with st.container(key=f"novela_{n['id']}", width=140):
                nueva = '<span class="novel-badge">Nueva</span>' if i == 0 else ""
                html(f'<div class="novel-card"><div class="novel-cover">'
                     f'<img src="{e(feeds.url_segura(n.get("cover")))}" alt="">{nueva}'
                     f'<span class="novel-wattpad-badge">Wattpad</span><div class="novel-cover-glow"></div></div>'
                     f'<div class="novel-title">{e(n["title"])}</div><div class="novel-meta">'
                     f'<span class="chapters">{e(str(total if total is not None else "?"))} caps. — clic para leer →</span>'
                     f'<span>{"✓ Completa" if n.get("completed") else "En curso"}</span></div></div>')
                if st.button(f"Ver capítulos de {n['title']}", key=f"nov_{n['id']}"):
                    ver_capitulos(n, total)

    if admin.activo():
        with st.expander("Admin · cantidad de capítulos (visible para todos)"):
            elegida = st.selectbox("Novela", lista, format_func=lambda s: s["title"])
            actual = caps.get(str(elegida["id"]), elegida.get("numParts") or 0)
            numero = st.number_input("Capítulos", 0, 9999, int(actual), key=f"num_{elegida['id']}")
            a, b = st.columns(2)
            if a.button("Guardar", type="primary"):
                feeds.guardar_cap(elegida["id"], numero)
                st.rerun()
            if b.button("Usar el de Wattpad"):
                feeds.guardar_cap(elegida["id"], None)
                st.rerun()

    vids = feeds.videos()
    encabezado("videos", "Últimos videos", f"{len(vids)} videos" if vids else "")
    if not vids:
        st.iframe(f"https://www.youtube.com/embed/videoseries?list=UU{config.YT_CHANNEL[2:]}", height=420)
    for inicio in range(0, len(vids), 3):
        for col, v in zip(st.columns(3), vids[inicio:inicio + 3]):
            with col.container(key=f"video_{v['id']}"):
                html(f'<div class="video-card"><div class="video-thumb">'
                     f'<img src="https://i.ytimg.com/vi/{e(v["id"])}/hqdefault.jpg" alt="">'
                     f'<div class="play-overlay"><div class="play-btn">▶</div></div></div>'
                     f'<div class="video-info"><div class="video-title">{e(v["title"])}</div>'
                     f'<div class="video-meta">{e(v["published"])}</div></div></div>')
                if st.button(f"Reproducir {v['title']}", key=f"play_{v['id']}"):
                    ver_video(v)

with lateral:
    html(f'<div class="ad-panel"><div class="ad-label">Publicidad</div><div class="ad-content">'
         f'<p class="ad-text">¿Quieres aparecer aquí?<br>Contacta con el canal para patrocinios y publicidad.</p>'
         f'<a class="ad-btn" href="{config.YT_URL}" target="_blank">Contactar</a></div></div>')

html(f'<footer class="es-pie">© 2026 Entropic System — <a href="{config.YT_URL}" target="_blank">YouTube</a> · '
     f'<a href="{config.WATTPAD_URL}" target="_blank">Wattpad</a> · <a href="{config.PATREON}" target="_blank">Patreon</a> · '
     f'<a href="{config.INSTAGRAM}" target="_blank">Instagram</a></footer>')
