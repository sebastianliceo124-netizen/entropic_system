import json
import re
import uuid

import streamlit as st

from es_app import admin, config, estilo, storage
from es_app import universo as u
from es_app.estilo import e, html
from es_app.pdf import crear_pdf

estilo.aplicar("personaje")
ss = st.session_state
ss.setdefault("pj", u.nuevo())
ss.setdefault("ver", 0)  # cambia al cargar otro personaje para reiniciar los campos
pj = ss.pj


def cargar(nuevo_pj, editando=None):
    ss.pj = nuevo_pj
    ss.editando = editando
    ss.ver += 1
    ss.pantalla = "ficha" if editando else "home"


def ir(pantalla):
    ss.pantalla = pantalla
    clave = {"faccion": "faccion", "race": "race", "tipoInvocacion": "tipoInvocacion", "familia": "familia", "dios": "dios"}.get(pantalla)
    if clave:
        ss.temp = pj[clave]
    elif pantalla == "subrace":
        ss.temp = pj["subrace"]
    elif pantalla == "aura":
        ss.temp = [a for a in (pj["aura1"], pj["aura2"]) if a]


def anotar(campo):
    pj[campo] = ss[f"{campo}_{ss.ver}"]


def texto(campo, etiqueta, area=True, **kw):
    key = f"{campo}_{ss.ver}"
    if key not in ss:
        ss[key] = pj[campo]
    widget = st.text_area if area else st.text_input
    widget(etiqueta, key=key, max_chars=u.TEXTOS[campo], on_change=anotar, args=(campo,), **kw)


def subir(campo):
    archivo = ss[f"{campo}_{ss.ver}"]
    if archivo:
        try:
            pj[campo] = u.comprimir_foto(archivo.getvalue())
        except Exception:
            ss.aviso = "No se pudo leer esa imagen."
        ss.ver += 1


def quitar(campo):
    pj[campo] = None
    ss.ver += 1


def subidor(campo, etiqueta):
    st.file_uploader(etiqueta, type=["png", "jpg", "jpeg", "webp"], key=f"{campo}_{ss.ver}",
                     on_change=subir, args=(campo,), label_visibility="collapsed")


# ---------- pantalla principal ----------
BANNERS = {
    "faccion": ("faccion", "Ministerio del Ánimus", "¿A qué ministerio imperial perteneces?"),
    "race": ("race", "Especie / Raza", "¿Cuál es tu origen biológico?"),
    "tipoInvocacion": ("tipoInvocacion", "Tipo de Invocación", "¿De qué naturaleza es tu invocación?"),
    "aura": ("aura", "Tipo de Invocador", "¿Qué tipo de invocador eres? (hasta 2)"),
    "familia": ("familia", "Familia / Casa", "¿A qué familia o casa perteneces? (opcional)"),
    "dios": ("dios", "Dios del Ánimus", "¿A cuál de los 20 dioses te encomiendas? (opcional)"),
}


def elegido(clave):
    """(texto de la insignia, subtítulo, archivo de icono)"""
    if clave == "aura":
        a = [u.buscar(u.AURAS, i) for i in (pj["aura1"], pj["aura2"]) if i]
        if not a:
            return None
        sub = "Amalgama — dos tipos de aura" if len(a) == 2 else a[0]["subtitle"]
        return " + ".join(x["name"] for x in a), sub, f"aura_{a[0]['id']}.png"
    x = u.buscar(u.ELECCIONES[clave], pj[clave])
    if not x:
        return None
    if clave == "race":
        return u.etiqueta_raza(pj), x["subtitle"], None
    sub = {"faccion": x.get("agent"), "tipoInvocacion": x["desc"], "familia": x["desc"],
           "dios": x.get("subtitle")}[clave]
    return x["name"], sub, f"familia_{x['id']}.png" if clave == "familia" else None


def banner(clave):
    pantalla, titulo, sub = BANNERS[clave]
    sel = elegido(clave)
    insignia = ""
    if sel:
        nombre, sub, icono = sel
        img = f'<img src="{estilo.data_uri(icono)}" alt="" style="width:14px;height:18px;object-fit:contain">' if icono else ""
        insignia = f'<div class="chosen-badge">✓ {img}<span>{e(nombre)}</span></div>'
    with st.container(key=f"banner_{clave}"):
        html(f'<div class="choice-banner {"chosen" if sel else ""}"><div class="choice-banner-bg"></div>'
             f'<div class="choice-banner-overlay"></div><div class="choice-banner-content">'
             f'<div class="choice-eyebrow">Elige</div><div class="choice-title">{titulo}</div>'
             f'<div class="choice-sub">{e(sub or "")}</div>{insignia}</div></div>')
        with st.container(key=f"acc_{clave}", horizontal=True, gap="small"):
            st.button("⛃", key=f"dado_{clave}", help="Elegir al azar", on_click=u.aleatorio, args=(pj, clave))
            st.button("Cambiar" if sel else "Ver opciones →", key=f"ver_{clave}",
                      type="secondary" if sel else "primary", on_click=ir, args=(pantalla,))


def usar_nombre(nombre=None):
    pj["name"] = ss[f"name_{ss.ver}"] = nombre or u.nombre_aleatorio()
    if nombre is None:
        ss.sugeridos = [u.nombre_aleatorio() for _ in range(3)]


def principal():
    with st.container(key="shell"):
        a, b, c = st.columns([6, 2, 2], vertical_alignment="center")
        with a:
            html('<div class="hero-eyebrow">Registro del Ánimus</div><div class="hero-title">Comienza tu historia...</div>'
                 '<div class="hero-sub">Tu personaje es una combinación de Raza, Aura, Facción y más.</div>')
        n = len(ss.guardados) if storage.listo() else 0
        b.button(f"Mis personajes · {n}", key="mis_btn", on_click=ir, args=("mis",), width="stretch")
        generar = c.empty()

        izq, der = st.columns([2.6, 1], gap="medium")
        with izq:
            html('<div class="section-divider">Facciones</div>')
            for fila in (("faccion", "race"), ("tipoInvocacion", "aura")):
                for col, clave in zip(st.columns(2), fila):
                    with col:
                        banner(clave)
            banner("familia")
            banner("dios")
            choque = u.advertencia(pj["familia"], pj["dios"])
            if choque:
                st.warning(choque, icon="⚠️")
            texto("trasfondo", "Trasfondo", height=180,
                  placeholder="Cuenta la historia de tu personaje: origen, pasado, motivaciones, relaciones...")
            texto("apariencia", "Apariencia", height=130,
                  placeholder="Describe el aspecto físico de tu personaje: estatura, complexión, rasgos, vestimenta...")
            texto("habilidad", "Habilidad especial", height=130,
                  placeholder="Describe la habilidad única de tu personaje, cómo funciona y cuáles son sus límites...")
            x, y = st.columns([3, 1])
            with x:
                texto("invocacion", "Invocación", height=150,
                      placeholder="Describe la invocación de tu personaje — nombre, apariencia, naturaleza...")
            with y.container(key="invfoto"):
                if pj["invocacionFoto"]:
                    html(f'<img class="es-invimg" src="{pj["invocacionFoto"]}" alt="Invocación">')
                    st.button("Quitar", key="q_inv", on_click=quitar, args=("invocacionFoto",))
                else:
                    subidor("invocacionFoto", "Imagen de la invocación")
        with der.container(key="retrato"):
            with st.container(key="arco"):
                dentro = (f'<img src="{pj["photo"]}" alt="Retrato">' if pj["photo"]
                          else '<span class="avatar-arch-icon">✦</span>')
                html(f'<div class="avatar-arch">{dentro}<div class="avatar-arch-cta">🖼 Elegir retrato</div></div>')
                subidor("photo", "Retrato")
            if pj["photo"]:
                st.button("Quitar retrato", key="q_photo", on_click=quitar, args=("photo",), width="stretch")
            texto("name", "Nombre", area=False, placeholder="Nombre del personaje…", label_visibility="collapsed")
            html('<div class="suggested-label">Nombres sugeridos</div>')
            ss.setdefault("sugeridos", [u.nombre_aleatorio() for _ in range(3)])
            with st.container(horizontal=True, gap="small"):
                st.button("⛃", key="chip_dado", on_click=usar_nombre, help="Generar nombre aleatorio")
                for i, nombre in enumerate(ss.sugeridos):
                    st.button(nombre, key=f"chip_{i}", on_click=usar_nombre, args=(nombre,))
        falta = u.faltantes(pj)
        generar.button("Generar ficha", key="generar", type="secondary" if falta else "primary",
                       on_click=ir, args=("ficha",), disabled=bool(falta), width="stretch",
                       help="Falta: " + ", ".join(falta) if falta else None)
        if ss.get("aviso"):
            st.info(ss.pop("aviso"))


# ---------- pantallas de elección ----------
def marcar(ident, multiple, opcional):
    if multiple:
        if ident in ss.temp:
            ss.temp.remove(ident)
        elif len(ss.temp) < 2:
            ss.temp.append(ident)
    else:
        ss.temp = None if opcional and ss.temp == ident else ident


def confirmar(clave):
    if clave == "aura":
        pj["aura1"], pj["aura2"] = (ss.temp + [None, None])[:2]
        return ir("home")
    pj[clave] = ss.temp
    if clave == "race":
        raza = u.buscar(u.RAZAS, ss.temp)
        subs = raza.get("subraces")
        if not u.buscar(subs or [], pj["subrace"]):
            pj["subrace"] = None
        if subs:
            return ir("subrace")
    ir("home")


def tarjeta(x, clave, activo, bloqueada, badge, multiple, opcional, marca):
    img = (f'<img src="{estilo.data_uri(f"{badge}_{x["id"]}.png")}" alt="" '
           'style="width:28px;height:28px;object-fit:contain">') if badge else ""
    tags = "".join(f'<span class="tag {x.get("tagStyle", "")}">{e(t)}</span>' for t in x.get("tags", []))
    sub = f'<div class="small-meta">{e(x["subtitle"])}</div>' if x.get("subtitle") else ""
    aviso = x.get("consequence") or x.get("risk")
    aviso = f'<div class="disorder-row">⚠ {e(aviso)}</div>' if aviso else ""
    for campo, rotulo in (("reino", "Reino"), ("creencias", "Creencias")):
        if x.get(campo):
            aviso += f'<div class="option-card-desc" style="margin-top:7px"><b>{rotulo}:</b> {e(x[campo])}</div>'
    choque = None
    if clave == "dios":
        choque = u.advertencia(pj["familia"], x["id"])
    elif clave == "familia":
        choque = u.advertencia(x["id"], pj["dios"])
    if choque:
        aviso += f'<div class="disorder-row">⚠ {e(choque)}</div>'
    chip = f'<div class="chosen-badge" style="margin-top:7px">{marca}</div>' if marca else ""
    fondo = ""
    if x.get("color"):
        fondo = f' style="background:linear-gradient(135deg,{x["color"]}18 0%,var(--surface) 60%)"'
    with st.container(key=f"op_{clave}_{x['id']}"):
        html(f'<div class="option-card {"selected" if activo else ""}" style="{"opacity:.35" if bloqueada else ""}">'
             f'<div class="option-card-bg"{fondo}></div><div class="option-card-overlay"></div>'
             f'<div class="option-card-content"><div class="option-card-title" style="display:flex;gap:8px;align-items:center">'
             f'{img}<span>{e(x["name"])}</span></div>{sub}<div class="tags-row">{tags}</div>'
             f'<div class="option-card-desc">{e(x["desc"])}</div>{aviso}{chip}</div><div class="arrow-btn">→</div></div>')
        st.button(f"Elegir {x['name']}", key=f"pick_{clave}_{x['id']}", on_click=marcar,
                  args=(x["id"], multiple, opcional), disabled=bloqueada)
    if activo and choque:
        st.warning(choque, icon="⚠️")
    if x.get("historia"):
        with st.expander(f"Leer la historia completa de {x['name']}"):
            for parrafo in x["historia"]:
                html(f'<p class="option-card-desc">{e(parrafo)}</p>')


def pantalla_lista(clave):
    raza = u.buscar(u.RAZAS, pj["race"])
    cfg = {  # eyebrow, título, subtítulo, lista, insignia, opcional, botón
        "faccion": ("Facciones Oficiales", "Ministerios del Ánimus.", "Las cinco ramas de poder del Imperio.",
                    u.FACCIONES, None, False, "Confirmar ministerio"),
        "race": ("Biología — Especie", "Elige tu Raza.", "", u.RAZAS, None, False, "Confirmar especie"),
        "tipoInvocacion": ("Naturaleza de la Invocación", "Elige el Tipo.",
                           "La composición de tu invocación determina qué ocurre contigo si esta es destruida en combate.",
                           u.TIPOS, None, True, "Confirmar tipo"),
        "familia": ("Linaje", "Elige tu Familia.", "Las grandes casas del Imperio, cada una con su propia doctrina y especialidad.",
                    u.FAMILIAS, "familia", True, "Confirmar familia"),
        "dios": ("Panteón del Ánimus", "Elige tu Dios.", "Las veinte deidades surgidas tras la Guerra de los Tres Cielos.",
                 u.DIOSES, "dios", True, "Confirmar dios"),
        "aura": ("Naturaleza del Aura", "Reclama tu Poder.", "", u.AURAS, "aura", False, "Confirmar invocadores"),
        "subrace": (f"{raza['name']} — Variantes" if raza else "", f"Elige tu tipo de {raza['name']}." if raza else "",
                    "", raza.get("subraces", []) if raza else [], None, False, "Confirmar variante"),
    }
    ceja, titulo, sub, lista, badge, opcional, boton = cfg[clave]
    multiple = clave == "aura"
    with st.container(key="lista"):
        st.button("← Volver", key="volver", on_click=ir, args=("race" if clave == "subrace" else "home",))
        html(f'<div class="list-eyebrow">{e(ceja)}</div><div class="list-title">{e(titulo)}</div>'
             f'<div class="hero-sub">{e(sub)}</div>')
        if multiple:
            html('<div class="aura-note"><strong>Amalgamas:</strong> puedes elegir hasta dos tipos. '
                 'Un tercero desgarraría tu mente.</div>')
        if clave in ("familia", "dios"):
            etiqueta = "Filtrar por nombre o " + ("palabra clave" if clave == "dios" else "especialidad")
            filtro = st.text_input(etiqueta, key=f"filtro_{clave}").strip().lower()
            lista = [f for f in lista
                     if filtro in " ".join([f["name"], f.get("subtitle", ""), *f["tags"]]).lower()]
        for x in lista:
            activo = x["id"] in ss.temp if multiple else ss.temp == x["id"]
            marca = ""
            if multiple and activo:
                marca = "1.º — Primaria" if ss.temp[0] == x["id"] else "2.º — Secundaria"
            tarjeta(x, clave, activo, multiple and not activo and len(ss.temp) == 2, badge, multiple, opcional, marca)
    with st.container(key="confirmar"):
        if opcional and not ss.temp:
            boton = "Continuar sin elegir"
        st.button(boton, key="ok", type="primary", width="stretch", disabled=not opcional and not ss.temp,
                  on_click=confirmar, args=(clave,))


# ---------- ficha y archivo ----------
def mis_personajes():
    if not storage.listo():
        st.info("Leyendo tu archivo...")
        return
    lista = ss.guardados
    limite = "sin límite (admin)" if admin.activo() else f"máximo {config.MAX_INVITADO}"
    st.caption(f"{len(lista)} guardados · {limite}. Se guardan en este navegador.")
    for c in reversed(lista):
        with st.container(border=True):
            a, b, d = st.columns([5, 1, 1], vertical_alignment="center")
            with a:
                html(f'<div class="mis-name">{e(c["name"] or "Sin nombre")}</div>'
                     f'<div class="mis-sub">{e(u.etiqueta_raza(c))}</div>')
            b.button("Abrir", key=f"abrir_{c['id']}", on_click=cargar,
                     args=(u.limpiar(c), c["id"]), width="stretch")
            with d.popover("Borrar", width="stretch"):
                if st.button("Confirmar", key=f"del_{c['id']}"):
                    ss.guardados = [x for x in lista if x["id"] != c["id"]]
                    st.rerun()
    if lista:
        st.download_button("Descargar copia de seguridad", json.dumps(lista, ensure_ascii=False),
                           "mis_personajes.json", "application/json")
    archivo = st.file_uploader("Importar copia de seguridad", type="json")
    if archivo and st.button("Importar"):
        try:
            datos = json.loads(archivo.getvalue())
            assert isinstance(datos, list)
        except (ValueError, AssertionError):
            st.error("El archivo no es una copia válida.")
            return
        ids = {c["id"] for c in lista}
        nuevos = [c for c in storage.validar_lista(datos) if c["id"] not in ids]
        if not admin.activo():
            nuevos = nuevos[:max(0, config.MAX_INVITADO - len(lista))]
        ss.guardados = lista + nuevos
        st.rerun()


def guardar(como_nuevo):
    lista = ss.guardados
    ident = None if como_nuevo else ss.get("editando")
    if any(c["id"] == ident for c in lista):
        ss.guardados = [{**pj, "id": ident} if c["id"] == ident else c for c in lista]
    elif not admin.activo() and len(lista) >= config.MAX_INVITADO:
        ss.aviso = f"Límite de {config.MAX_INVITADO} personajes. Borra uno antes de guardar."
        return
    else:
        ss.editando = uuid.uuid4().hex[:12]
        ss.guardados = lista + [{**pj, "id": ss.editando}]
    ss.aviso = "Personaje guardado."


def ficha():
    filas = dict(u.filas_ficha(pj))
    raza = u.etiqueta_raza(pj)
    auras = [u.buscar(u.AURAS, i) for i in (pj["aura1"], pj["aura2"]) if i]
    tipo = ("Amalgama: " if len(auras) == 2 else "") + " + ".join(a["name"] for a in auras)

    def valor(texto, icono=None):
        vacio = "ficha-empty" if texto.startswith(("Sin ", "—")) else ""
        img = f'<img src="{estilo.data_uri(icono)}" alt="" style="width:24px;height:30px;object-fit:contain;margin-right:8px;vertical-align:middle">' if icono else ""
        return f'<div class="ficha-val {vacio}">{img}{e(texto)}</div>'

    def fila(k, contenido, clase=""):
        return f'<div class="ficha-row {clase}"><div class="ficha-key">{k}</div>{contenido}</div>'

    foto = f'<img src="{pj["photo"]}" alt="">' if pj["photo"] else "<span>✦</span>"
    fondo = f'<img class="ficha-hero-img" src="{pj["photo"]}" alt="">' if pj["photo"] else ""
    inv = valor(filas["Invocación"])
    if pj["invocacionFoto"]:
        inv += f'<img class="es-invimg" style="margin:10px" src="{pj["invocacionFoto"]}" alt="">'
    sub_auras = "".join(
        f'<div class="ficha-sub-row"><div class="ficha-sub-label">{etq}</div>'
        f'{valor(filas[k], "aura_" + pj[c] + ".png" if pj[c] else None)}</div>'
        for etq, k, c in (("Primaria", "Aura primaria", "aura1"), ("Secundaria", "Aura secundaria", "aura2")))
    tabla = "".join([
        fila("Nombre", valor(filas["Nombre"])),
        fila("Especie", valor(filas["Especie"])),
        fila("Familia", valor(filas["Familia"], "familia_" + pj["familia"] + ".png" if pj["familia"] else None)),
        fila("Facción", valor(filas["Facción"])),
        fila("Dios", valor(filas["Dios"])),
        fila("Invocación", inv),
        fila("Tipo", valor(filas["Tipo"])),
        fila("Apariencia", valor(filas["Apariencia"]), "very-tall"),
        fila("Trasfondo", valor(filas["Trasfondo"]), "very-tall"),
        fila("Invocadores", f'<div class="ficha-val-block">{sub_auras}</div>'),
        fila("Habilidad", valor(filas["Habilidad"]), "very-tall"),
        fila("Riesgo mental", valor(filas["Riesgo mental"])),
    ])
    nombre = re.sub(r"[^\w]+", "_", pj["name"].strip()) or "personaje"
    guardado = storage.listo() and any(c["id"] == ss.get("editando") for c in ss.guardados)
    with st.container(key="ficha"):
        html(f'<div class="ficha-hero">{fondo}<div class="ficha-hero-overlay"></div><div class="ficha-hero-content">'
             f'<div class="ficha-avatar">{foto}</div><div><div class="ficha-name">{e(filas["Nombre"])}</div>'
             f'<div class="ficha-type">{e(raza + " · " + tipo)}</div></div></div></div>'
             f'<div class="ficha-title-bar"><span class="ficha-title-label">Ficha de personaje</span>'
             f'<span class="ficha-stamp">Ánimus Registry</span></div><div class="ficha-table">{tabla}</div>')
        st.button("Guardar cambios" if guardado else "Guardar personaje", key="guardar", on_click=guardar,
                  args=(False,), disabled=not storage.listo(), width="stretch")
        if guardado:
            st.button("Guardar como copia", on_click=guardar, args=(True,), width="stretch")
        st.download_button("Descargar como PDF", lambda: crear_pdf(dict(pj)), f"ficha_{nombre}.pdf",
                           "application/pdf", type="primary", width="stretch")
        st.button("Editar personaje", on_click=ir, args=("home",), width="stretch")
        st.button("Crear otro personaje", on_click=cargar, args=(u.nuevo(),), width="stretch")
        st.button("Mis personajes", on_click=ir, args=("mis",), width="stretch")
        if ss.get("aviso"):
            st.info(ss.pop("aviso"))


with st.container(key="inicio"):
    st.page_link("views/inicio.py", label="Inicio", icon=":material/home:")
pantalla = ss.setdefault("pantalla", "home")
if pantalla == "home":
    principal()
elif pantalla == "ficha" and not u.faltantes(pj):
    ficha()
elif pantalla == "mis":
    with st.container(key="ficha"):
        st.button("← Volver", key="volver", on_click=ir, args=("home",))
        html('<div class="hero-eyebrow">Archivo del Ánimus</div><div class="hero-title">Mis personajes</div>')
        mis_personajes()
elif pantalla in ("faccion", "race", "subrace", "tipoInvocacion", "familia", "dios", "aura"):
    pantalla_lista(pantalla)
else:
    principal()
