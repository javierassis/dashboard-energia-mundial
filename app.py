"""
Dashboard interactivo - Tarea 4
Curso: Programación para el análisis de datos (203008069) - UNAD
Autor: Francisco Javier Zapa Doria - Grupo 203008069_1

Extensión comunicativa del EDA de la Tarea 3 sobre la Global Power Plant
Database (WRI, v1.3.0). No es un análisis nuevo: usa los mismos datos, la
misma clasificación fósil/renovable y la misma prueba t de Welch.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy import stats

# ---------------------------------------------------------------------------
# 1. Configuración general de la página
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Plantas eléctricas del mundo | EDA",
    page_icon="⚡",
    layout="wide",
)

CARPETA = Path(__file__).parent
ARCHIVO_DATOS = CARPETA / "global_power_plant_database.csv"
ARCHIVO_NARRATIVA = CARPETA / "narrativa.md"

# Clasificación usada en la Tarea 3 (Parte 1, prueba t)
FOSILES = ["Coal", "Gas", "Oil", "Petcoke"]
RENOVABLES = ["Solar", "Wind", "Hydro", "Biomass", "Geothermal", "Wave and Tidal"]

# Nombres en español para que la audiencia no técnica entienda las etiquetas
NOMBRES_ES = {
    "Solar": "Solar", "Hydro": "Hidroeléctrica", "Wind": "Eólica",
    "Gas": "Gas", "Coal": "Carbón", "Oil": "Petróleo", "Biomass": "Biomasa",
    "Waste": "Residuos", "Nuclear": "Nuclear", "Geothermal": "Geotérmica",
    "Storage": "Almacenamiento", "Other": "Otro", "Cogeneration": "Cogeneración",
    "Petcoke": "Coque de petróleo", "Wave and Tidal": "Olas y mareas",
}

# Colores fijos por grupo: el mismo grupo tiene el mismo color en todo el tablero
COLORES_GRUPO = {
    "Fósil": "#8C564B",
    "Renovable": "#2CA02C",
    "Nuclear": "#9467BD",
    "Otras": "#7F7F7F",
}

# Paso del deslizador de capacidad (MW): escala aproximadamente logarítmica,
# porque la capacidad va de 1 MW a 22 500 MW y la mayoría de plantas son pequeñas.
PASOS_CAPACIDAD = [1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 22500]


def num(valor: float, decimales: int = 0) -> str:
    """Formatea números al estilo colombiano: 1.234,5 (punto para miles, coma decimal)."""
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")



# ---------------------------------------------------------------------------
# 2. Carga y preparación de datos (en caché para no releer el CSV en cada clic)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando la base de plantas eléctricas...")
def cargar_datos(ruta: Path) -> pd.DataFrame:
    """Lee solo las columnas que usa el tablero y agrega columnas derivadas."""
    columnas = [
        "country_long", "name", "primary_fuel", "capacity_mw",
        "commissioning_year", "latitude", "longitude", "generation_gwh_2019",
    ]
    df = pd.read_csv(ruta, usecols=columnas, low_memory=False)

    # Grupo de fuente (misma regla de la Tarea 3)
    df["grupo"] = np.select(
        [df["primary_fuel"].isin(FOSILES),
         df["primary_fuel"].isin(RENOVABLES),
         df["primary_fuel"].eq("Nuclear")],
        ["Fósil", "Renovable", "Nuclear"],
        default="Otras",
    )
    # T4-B: si aparece un combustible sin traducción, se conserva su nombre original
    df["fuente"] = df["primary_fuel"].map(NOMBRES_ES).fillna(df["primary_fuel"])
    # Algunos años vienen con decimales (promedio de unidades): se toma el año entero
    df["anio"] = np.floor(df["commissioning_year"]).astype("Int64")
    return df


# T4-B: mensaje claro si el archivo de datos no está junto a app.py
if not ARCHIVO_DATOS.exists():
    st.error(f"No se encontró el archivo de datos `{ARCHIVO_DATOS.name}` junto a app.py.")
    st.stop()

df = cargar_datos(ARCHIVO_DATOS)


# ---------------------------------------------------------------------------
# 3. Barra lateral: filtros
# ---------------------------------------------------------------------------
def restablecer_filtros():
    """T4-B: borra el estado de los filtros para volver a la vista sin filtros."""
    for clave in list(st.session_state.keys()):
        if clave.startswith("f_"):
            del st.session_state[clave]


with st.sidebar:
    st.header("🔎 Filtros")
    st.caption("Todo el tablero se actualiza con estos filtros.")
    st.button("↺ Restablecer filtros", on_click=restablecer_filtros, width="stretch")

    # Filtro categórico 1 (selectbox): grupo de fuente
    grupo_sel = st.selectbox(
        "Tipo de fuente de energía",
        ["Todas", "Fósil", "Renovable", "Nuclear", "Otras"],
        help="Fósil: carbón, gas, petróleo y coque. Renovable: solar, eólica, "
             "hidroeléctrica, biomasa, geotérmica y mareas.",
        key="f_grupo",
    )
    base_grupo = df if grupo_sel == "Todas" else df[df["grupo"] == grupo_sel]

    # Filtro categórico 2 (multiselect): fuentes específicas dentro del grupo
    opciones_fuente = sorted(base_grupo["fuente"].unique())
    fuentes_sel = st.multiselect(
        "Fuentes específicas",
        opciones_fuente,
        default=opciones_fuente,
        help="Suprima o adicione fuentes para comparar.",
        key=f"f_fuentes_{grupo_sel}",  # un estado por tipo de fuente
    )

    # Filtro categórico 3 (selectbox): país
    paises = ["Todos los países"] + sorted(df["country_long"].unique())
    pais_sel = st.selectbox("País", paises, key="f_pais")

    # Filtro numérico 1 (slider): tamaño de la planta
    cap_min, cap_max = st.select_slider(
        "Tamaño de la planta (MW)",
        options=PASOS_CAPACIDAD,
        value=(PASOS_CAPACIDAD[0], PASOS_CAPACIDAD[-1]),
        help="MW (megavatios) mide cuánta electricidad puede producir la planta "
             "a plena marcha. 1 MW alcanza para abastecer a cientos de hogares.",
        key="f_capacidad",
    )

    # Filtro numérico 2 (slider): año de entrada en operación
    anio_min_df, anio_max_df = int(df["anio"].min()), int(df["anio"].max())
    anio_min, anio_max = st.slider(
        "Año de entrada en operación",
        min_value=anio_min_df, max_value=anio_max_df,
        value=(anio_min_df, anio_max_df),
        key="f_anio",
    )
    incluir_sin_anio = st.checkbox(
        "Incluir plantas sin año registrado",
        value=True,
        help="La mitad de las plantas no tiene año registrado en la base.",
        key="f_sin_anio",
    )

    st.divider()
    st.caption("Fuente: Global Power Plant Database v1.3.0 — World Resources Institute (WRI).")


# ---------------------------------------------------------------------------
# 4. Aplicación de filtros
# ---------------------------------------------------------------------------
filtro = (
    base_grupo["fuente"].isin(fuentes_sel)
    & base_grupo["capacity_mw"].between(cap_min, cap_max)
)
if pais_sel != "Todos los países":
    filtro &= base_grupo["country_long"].eq(pais_sel)

en_rango_anio = base_grupo["anio"].between(anio_min, anio_max).fillna(False)
filtro &= (en_rango_anio | base_grupo["anio"].isna()) if incluir_sin_anio else en_rango_anio

dff = base_grupo[filtro].copy()


# ---------------------------------------------------------------------------
# 5. Encabezado
# ---------------------------------------------------------------------------
st.title("⚡ ¿Cuál es la forma en que se produce la electricidad en el mundo?")
st.markdown(
    "Tablero interactivo de las **34 936 plantas de generación eléctrica** de "
    "**167 países** registradas en la *Global Power Plant Database* del World "
    "Resources Institute. Use los filtros de la izquierda para explorar por tipo "
    "de fuente, país, tamaño y año."
)

# Filtros activos visibles bajo el título (el lector sabe qué está mirando)
activos = [
    f"Fuente: {grupo_sel}",
    f"{len(fuentes_sel)} de {len(opciones_fuente)} fuentes",
    f"País: {pais_sel}",
    f"Tamaño: {num(cap_min)} a {num(cap_max)} MW",
    f"Años: {anio_min} a {anio_max}" + (" (incluye plantas sin año)" if incluir_sin_anio else ""),
]
st.caption("**Filtros activos:** " + " · ".join(activos))

if dff.empty:
    st.warning("Ninguna planta cumple los filtros elegidos. Amplíe la selección "
               "o use el botón «Restablecer filtros» de la barra lateral.")
    st.stop()

# ---------------------------------------------------------------------------
# 6. Vista general: métricas clave arriba, antes de las pestañas
#    (principio "primero la vista general, luego filtros y detalle")
# ---------------------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Número de plantas", num(len(dff)))
c2.metric(
    "Tamaño promedio",
    f"{num(dff['capacity_mw'].mean(), 1)} MW",
    help="Media: la capacidad total dividida entre el número de plantas.",
)
c3.metric(
    "Variación entre plantas",
    f"{num(dff['capacity_mw'].std(), 1)} MW" if len(dff) > 1 else "—",
    help="Desviación estándar: cuánto se alejan, en promedio, las plantas del "
         "tamaño promedio. Un valor alto significa que conviven plantas muy "
         "pequeñas con plantas enormes.",
)
c4.metric("Capacidad total", f"{num(dff['capacity_mw'].sum() / 1000, 1)} GW",
          help="1 GW = 1 000 MW.")

tab_expl, tab_viz, tab_val, tab_hall = st.tabs(
    ["📋 Exploración de datos", "📊 Visualizaciones",
     "✅ Validación estadística", "💡 Hallazgos y acerca del análisis"]
)


# ---------------------------------------------------------------------------
# 7. Sección: Exploración de datos
# ---------------------------------------------------------------------------
with tab_expl:
    st.subheader("Detalle de las plantas seleccionadas")

    # Métricas complementarias de la Tarea 3: mediana, coeficiente de variación
    # y valores atípicos con el rango intercuartílico (IQR)
    cap = dff["capacity_mw"]
    q1, q3 = cap.quantile([0.25, 0.75])
    limite_sup = q3 + 1.5 * (q3 - q1)
    atipicas = int((cap > limite_sup).sum())

    e1, e2, e3 = st.columns(3)
    e1.metric("Planta típica (mediana)", f"{num(cap.median(), 1)} MW",
              help="La mitad de las plantas es más pequeña que este valor.")
    e2.metric(
        "Variación relativa",
        f"{num(cap.std() / cap.mean() * 100)} %" if len(dff) > 1 else "—",
        help="Coeficiente de variación: la variación comparada con el promedio. "
             "Por encima de 100 % indica plantas de tamaños muy distintos.",
    )
    e3.metric(
        "Plantas excepcionalmente grandes",
        f"{num(atipicas)} ({num(atipicas / len(dff) * 100, 1)} %)",
        help=f"Plantas de más de {num(limite_sup, 1)} MW: muy por encima del rango "
             "habitual de la selección (regla del rango intercuartílico de la Tarea 3).",
    )
    st.caption(
        "Cómo interpretarlo: cuando el promedio de arriba es mucho mayor que la planta típica, "
        "unas pocas plantas gigantes están elevando el promedio."
    )

    tabla = (
        dff[["name", "country_long", "fuente", "grupo", "capacity_mw", "anio",
             "generation_gwh_2019"]]
        .sort_values("capacity_mw", ascending=False)
    )
    st.dataframe(
        tabla,
        hide_index=True,
        width="stretch",
        height=380,
        column_config={
            "name": "Planta",
            "country_long": "País",
            "fuente": "Fuente",
            "grupo": "Tipo",
            "capacity_mw": st.column_config.NumberColumn("Capacidad (MW)", format="%.1f"),
            "anio": st.column_config.NumberColumn("Año de operación", format="%d"),
            "generation_gwh_2019": st.column_config.NumberColumn(
                "Energía producida 2019 (GWh)", format="%.1f"),
        },
    )
    st.download_button(
        "⬇️ Descargar la selección (CSV)",
        tabla.to_csv(index=False).encode("utf-8"),
        file_name="plantas_filtradas.csv",
        mime="text/csv",
    )

    # Estadísticas por fuente: equivalente a groupby("primary_fuel").describe() de la Tarea 3
    st.markdown("#### Resumen por fuente de energía")
    resumen = (
        dff.groupby("fuente")["capacity_mw"]
        .agg(plantas="size", promedio="mean", tipica="median",
             variacion="std", maxima="max", total="sum")
        .sort_values("total", ascending=False)
        .reset_index()
    )
    resumen["total"] /= 1000
    st.dataframe(
        resumen,
        hide_index=True,
        width="stretch",
        column_config={
            "fuente": "Fuente",
            "plantas": st.column_config.NumberColumn("Plantas", format="%d"),
            "promedio": st.column_config.NumberColumn("Tamaño promedio (MW)", format="%.1f"),
            "tipica": st.column_config.NumberColumn("Planta típica (MW)", format="%.1f"),
            "variacion": st.column_config.NumberColumn("Variación (MW)", format="%.1f"),
            "maxima": st.column_config.NumberColumn("Planta más grande (MW)", format="%.0f"),
            "total": st.column_config.NumberColumn("Capacidad total (GW)", format="%.1f"),
        },
    )
    st.caption("Cómo leerlo: cada fila resume una fuente. Compare el tamaño promedio con "
               "la planta típica para ver en qué fuentes hay unas pocas plantas gigantes.")


# ---------------------------------------------------------------------------
# 8. Sección: Visualizaciones (gráficos de la Tarea 3, Parte 3, ahora interactivos)
# ---------------------------------------------------------------------------
with tab_viz:
    # Resumen por fuente, reutilizado por varios gráficos
    por_fuente = (
        dff.groupby(["fuente", "grupo"], as_index=False)
        .agg(plantas=("capacity_mw", "size"), capacidad_gw=("capacity_mw", "sum"))
    )
    por_fuente["capacidad_gw"] /= 1000

    col_a, col_b = st.columns(2)

    # 7.1 Barras: capacidad total por fuente
    with col_a:
        fig_bar = px.bar(
            por_fuente.sort_values("capacidad_gw"),
            x="capacidad_gw", y="fuente", color="grupo", orientation="h",
            color_discrete_map=COLORES_GRUPO,
            labels={"capacidad_gw": "Capacidad total (GW)", "fuente": "", "grupo": "Tipo"},
            title="¿Qué fuentes aportan más capacidad eléctrica?",
            hover_data={"plantas": True},
        )
        fig_bar.update_yaxes(categoryorder="total ascending")
        st.plotly_chart(fig_bar, width="stretch")
        st.caption("Cómo leerlo: cada barra suma la capacidad de todas las plantas de esa "
                   "fuente; las más largas son las que más electricidad pueden producir.")

    # 7.2 Torta: participación por tipo de fuente
    with col_b:
        por_grupo = dff.groupby("grupo", as_index=False)["capacity_mw"].sum()
        fig_pie = px.pie(
            por_grupo, names="grupo", values="capacity_mw", hole=0.45,
            color="grupo", color_discrete_map=COLORES_GRUPO,
            title="Participación de cada tipo de fuente en la capacidad total",
        )
        fig_pie.update_traces(textinfo="percent+label",
                              hovertemplate="%{label}: %{value:,.0f} MW<extra></extra>")
        st.plotly_chart(fig_pie, width="stretch")
        st.caption("Cómo leerlo: el anillo completo es toda la capacidad seleccionada; "
                   "cada color muestra qué parte aporta cada tipo de fuente.")

    # 7.3 Diagrama de caja: tamaño de las plantas por fuente (escala logarítmica)
    orden = (dff.groupby("fuente")["capacity_mw"].median()
             .sort_values(ascending=False).index.tolist())
    fig_box = px.box(
        dff, x="fuente", y="capacity_mw", color="grupo",
        color_discrete_map=COLORES_GRUPO, category_orders={"fuente": orden},
        log_y=True, points=False,
        labels={"capacity_mw": "Tamaño de la planta (MW, escala logarítmica)",
                "fuente": "", "grupo": "Tipo"},
        title="¿Qué tan grandes son las plantas de cada fuente?",
    )
    fig_box.update_layout(boxmode="overlay")
    st.plotly_chart(fig_box, width="stretch")
    st.caption(
        "Cómo leerlo: la línea dentro de cada caja es el tamaño de la planta típica; "
        "la caja agrupa a la mitad central de las plantas. El eje vertical crece de 10 "
        "en 10 (1, 10, 100, 1 000 MW) para que quepan plantas pequeñas y gigantes."
    )

    # 7.4 Tendencia temporal combinada: plantas nuevas por año y su tamaño promedio
    con_anio = dff.dropna(subset=["anio"])
    con_anio = con_anio[con_anio["anio"] >= 1950]
    if not con_anio.empty:
        tend = (con_anio.groupby("anio")["capacity_mw"]
                .agg(plantas="size", promedio="mean").reset_index())
        fig_tend = go.Figure()
        fig_tend.add_bar(x=tend["anio"], y=tend["plantas"], name="Plantas nuevas",
                         marker_color="#9ECAE1")
        fig_tend.add_scatter(x=tend["anio"], y=tend["promedio"], name="Tamaño promedio (MW)",
                             mode="lines", line=dict(color="#D62728", width=2), yaxis="y2")
        fig_tend.update_layout(
            title="Plantas que entraron en operación cada año (desde 1950) y su tamaño promedio",
            xaxis_title="Año de entrada en operación",
            yaxis=dict(title="Plantas nuevas"),
            yaxis2=dict(title="Tamaño promedio (MW)", overlaying="y", side="right"),
            legend=dict(orientation="h", y=-0.2),
        )
        st.plotly_chart(fig_tend, width="stretch")
        st.caption("Cómo leerlo: las barras cuentan las plantas que empezaron a operar cada año; "
                   "la línea roja muestra qué tan grandes fueron en promedio. Solo incluye "
                   "plantas con año registrado (la mitad de la base).")

    col_c, col_d = st.columns(2)

    # 7.5 Dispersión: capacidad frente a energía producida en 2019
    with col_c:
        disp = dff.dropna(subset=["generation_gwh_2019"])
        disp = disp[disp["generation_gwh_2019"] > 0]
        if len(disp) > 2:
            fig_sc = px.scatter(
                disp, x="capacity_mw", y="generation_gwh_2019", color="grupo",
                color_discrete_map=COLORES_GRUPO, log_x=True, log_y=True, opacity=0.6,
                hover_name="name", hover_data={"country_long": True},
                labels={"capacity_mw": "Tamaño (MW)",
                        "generation_gwh_2019": "Energía producida en 2019 (GWh)",
                        "grupo": "Tipo", "country_long": "País"},
                title="Las plantas más grandes producen más energía",
            )
            st.plotly_chart(fig_sc, width="stretch")
            st.caption(f"Cómo leerlo: cada punto es una planta. Los puntos suben hacia la derecha: "
                       f"las plantas más grandes tienden a producir más energía, aunque no "
                       f"siempre. {num(len(disp))} plantas con producción reportada en 2019.")
        else:
            st.info("No hay suficientes plantas con producción reportada en 2019 para este filtro.")

    # 7.6 Mapa: ubicación de las plantas (versión interactiva del mapa Folium)
    with col_d:
        muestra = dff.sample(min(len(dff), 8000), random_state=42)
        fig_map = px.scatter_geo(
            muestra, lat="latitude", lon="longitude", color="grupo",
            size="capacity_mw", size_max=18, color_discrete_map=COLORES_GRUPO,
            hover_name="name",
            hover_data={"fuente": True, "capacity_mw": ":.0f",
                        "latitude": False, "longitude": False},
            labels={"grupo": "Tipo", "capacity_mw": "MW", "fuente": "Fuente"},
            projection="natural earth",
            title="¿Dónde están las plantas?",
        )
        fig_map.update_layout(margin=dict(l=0, r=0, t=50, b=0))
        st.plotly_chart(fig_map, width="stretch")
        st.caption("Cómo leerlo: cada círculo es una planta; su tamaño indica su capacidad. "
                   "Acerque el mapa para ver una región.")
        if len(dff) > 8000:
            st.caption("Para que el mapa cargue rápido se muestran 8 000 plantas al azar.")


# ---------------------------------------------------------------------------
# 9. Sección: Validación estadística (prueba t de Welch de la Tarea 3, Parte 1)
# ---------------------------------------------------------------------------
def prueba_welch(datos: pd.DataFrame):
    """Compara la capacidad media de plantas fósiles y renovables (t de Welch)."""
    fos = datos.loc[datos["grupo"] == "Fósil", "capacity_mw"]
    ren = datos.loc[datos["grupo"] == "Renovable", "capacity_mw"]
    if len(fos) < 2 or len(ren) < 2:
        return None
    t, p = stats.ttest_ind(fos, ren, equal_var=False)
    # Tamaño del efecto (d de Cohen con desviación combinada)
    d = (fos.mean() - ren.mean()) / np.sqrt((fos.var() + ren.var()) / 2)
    return {"n_fos": len(fos), "n_ren": len(ren), "media_fos": fos.mean(),
            "media_ren": ren.mean(), "t": t, "p": p, "d": d}


@st.cache_data
def welch_referencia():
    """T4-B: la prueba sobre la base completa no cambia con los filtros; se calcula una vez."""
    return prueba_welch(df)


with tab_val:
    st.subheader("¿Las plantas fósiles son realmente más grandes que las renovables?")
    st.markdown(
        "En la Tarea 3 se comparó el tamaño promedio de las plantas **fósiles** "
        "(carbón, gas, petróleo y coque) con el de las **renovables** (solar, eólica, "
        "hidroeléctrica, biomasa, geotérmica y mareas) mediante una *prueba t de Welch*: "
        "un cálculo que indica si la diferencia entre dos promedios es lo bastante grande "
        "como para descartar que se deba a la casualidad."
    )

    ref = welch_referencia()  # Resultado de la Tarea 3: base completa, sin filtros
    r1, r2, r3 = st.columns(3)
    r1.metric("Planta fósil promedio", f"{num(ref['media_fos'])} MW")
    r2.metric("Planta renovable promedio", f"{num(ref['media_ren'])} MW")
    r3.metric("Diferencia", f"{num(ref['media_fos'] / ref['media_ren'], 1)} veces más grande")

    st.success(
        "**En palabras sencillas:** en promedio, una planta fósil es casi **siete veces más "
        "grande** que una renovable, y la diferencia es tan amplia y consistente en miles "
        "de plantas que es prácticamente imposible que sea producto del azar. Esto no "
        "dice que una tecnología sea mejor que otra: muestra que el mundo genera con "
        "pocas plantas fósiles muy grandes y con muchas plantas renovables más pequeñas."
    )

    with st.expander("Ver detalle técnico (resultado de la Tarea 3)"):
        st.markdown(
            f"- Plantas fósiles: **{num(ref['n_fos'])}** · renovables: **{num(ref['n_ren'])}**\n"
            f"- Estadístico t de Welch = **{num(ref['t'], 2)}**, valor p < 0,001\n"
            f"- Tamaño del efecto (d de Cohen) = **{num(ref['d'], 2)}**\n"
            "- Se usó Welch porque las dos variaciones son muy distintas. Con muestras tan "
            "grandes casi cualquier diferencia resulta significativa, por eso se reporta "
            "también el tamaño del efecto."
        )

    st.divider()
    st.markdown("#### La misma comparación con los filtros que usted eligió")
    res = prueba_welch(dff)
    if res is None:
        st.info("Para comparar se necesitan al menos dos plantas fósiles y dos renovables "
                "en la selección. Elija 'Todas' en el tipo de fuente o amplíe los filtros.")
    else:
        medias = pd.DataFrame({
            "Tipo": ["Fósil", "Renovable"],
            "Tamaño promedio (MW)": [res["media_fos"], res["media_ren"]],
        })
        fig_med = px.bar(
            medias, x="Tipo", y="Tamaño promedio (MW)", color="Tipo",
            color_discrete_map=COLORES_GRUPO, text_auto=".0f",
            title="Tamaño promedio de una planta: fósil frente a renovable",
        )
        fig_med.update_layout(showlegend=False)
        st.plotly_chart(fig_med, width="stretch")

        if res["p"] < 0.05:
            mayor = "fósiles" if res["media_fos"] > res["media_ren"] else "renovables"
            st.success(
                f"Con su selección, las plantas **{mayor}** son más grandes en promedio y "
                "la diferencia es lo bastante clara como para no atribuirla al azar."
            )
        else:
            st.warning(
                "Con su selección, la diferencia de tamaño **no es lo bastante clara**: "
                "podría deberse al azar (por ejemplo, porque hay pocas plantas)."
            )
        valor_p = "< 0,001" if res["p"] < 0.001 else f"= {num(res['p'], 3)}"
        st.caption(f"Detalle técnico: t = {num(res['t'], 2)} · valor p {valor_p} · "
                   f"fósiles = {num(res['n_fos'])} · renovables = {num(res['n_ren'])}")


# ---------------------------------------------------------------------------
# 10. Sección: Hallazgos (narrativa para audiencia no técnica) y acerca del análisis
# ---------------------------------------------------------------------------
with tab_hall:
    # La narrativa se guarda en narrativa.md para poder editarla sin tocar el código.
    # Es el texto final del ejercicio de IA T4-C.
    st.markdown(ARCHIVO_NARRATIVA.read_text(encoding="utf-8"))

    st.markdown("#### Lo que muestran los datos")
    h1, h2 = st.columns(2)

    # Visualización 1 de la narrativa: número de plantas frente a capacidad
    with h1:
        comp = (dff[dff["grupo"].isin(["Fósil", "Renovable"])]
                .groupby("grupo")["capacity_mw"].agg(["size", "sum"]))
        if len(comp) == 2:
            comp = comp / comp.sum() * 100
            comp_largo = (comp.rename(columns={"size": "Número de plantas",
                                               "sum": "Capacidad para producir energía"})
                          .reset_index()
                          .melt(id_vars="grupo", var_name="Medida", value_name="Porcentaje"))
            fig_h1 = px.bar(
                comp_largo, x="Medida", y="Porcentaje", color="grupo",
                color_discrete_map=COLORES_GRUPO, text_auto=".0f",
                labels={"Medida": "", "Porcentaje": "% del total", "grupo": "Tipo"},
                title="Hay más plantas renovables, pero las fósiles aportan más capacidad",
            )
            st.plotly_chart(fig_h1, width="stretch")
            st.caption("Las renovables son la mayoría de las plantas, pero las fósiles, "
                       "al ser más grandes, concentran la mayor parte de la capacidad.")
        else:
            st.info("Seleccione plantas fósiles y renovables para ver esta comparación.")

    # Visualización 2 de la narrativa: tamaño de las plantas nuevas por década
    with h2:
        dec = dff.dropna(subset=["anio"]).copy()
        dec = dec[dec["anio"] >= 1960]
        if not dec.empty:
            dec["Década"] = (dec["anio"] // 10 * 10).astype(int).astype(str) + "s"
            tam = dec.groupby("Década", as_index=False)["capacity_mw"].median()
            fig_h2 = px.bar(
                tam, x="Década", y="capacity_mw", text_auto=".0f",
                color_discrete_sequence=["#1F77B4"],
                labels={"capacity_mw": "Tamaño de la planta típica (MW)"},
                title="Las plantas nuevas son cada vez más pequeñas",
            )
            st.plotly_chart(fig_h2, width="stretch")
            st.caption("Tamaño de la planta típica según la década en que entró en operación "
                       "(solo plantas con año registrado).")

    with st.expander("ℹ️ Acerca del análisis"):
        st.markdown(
            "- **Datos:** Global Power Plant Database v1.3.0, World Resources Institute "
            "(WRI), con plantas de 167 países. Es el mismo dataset del EDA de la Tarea 3.\n"
            "- **Qué mide:** la *capacidad* (MW) es cuánta electricidad puede producir una "
            "planta a plena marcha; la *generación* (GWh) es la energía que realmente produjo.\n"
            "- **Limitaciones:** la mitad de las plantas no tiene año de operación y solo "
            "una de cada cuatro reporta su producción real de 2019. Las conclusiones "
            "describen el parque registrado, no explican sus causas.\n"
            "- **Autor:** Francisco Javier Zapa Doria · Programación para el análisis de "
            "datos (203008069) · ECBTI – UNAD · 2026."
        )
