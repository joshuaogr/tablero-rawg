"""Tablero Streamlit — Videojuegos populares (RAWG API).
UPV Querétaro · Herramientas de Visualización · IDIA224 · Unidad III

Reglas que cumple:
- API con llave, JSON, +200 registros tras limpiar, 2 numéricas
  (rating, ratings_count / metacritic) y fecha + categoría (género).
- 3+ st.metric, 2+ filtros reales, 4 gráficas de 4 tipos de pregunta.
- @st.cache_data para no agotar el límite (20 000 req/mes en RAWG).
- Sin pantalla roja: falta de token, error de API o sin datos -> mensaje y stop.
- Paleta del curso: gris #B9C3D1 contexto, azul #1C4C9A destaque,
  #E69F00, #56B4E9, #009E73, #0072B2 para varias series.
"""

import requests
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------- Paleta del curso ----------
GRIS = "#B9C3D1"
AZUL = "#1C4C9A"
PALETA = ["#1C4C9A", "#E69F00", "#56B4E9", "#009E73", "#0072B2"]

st.set_page_config(
    page_title="Videojuegos populares · RAWG",
    page_icon="🎮",
    layout="wide",
)

st.title("🎮 Videojuegos populares: ¿qué gusta, qué se vota y cuándo salió?")
st.markdown(
    "Tablero con datos en vivo de la **RAWG Video Games Database API**. "
    "Cada juego trae su valoración, cuántas personas lo valoraron, "
    "su nota en Metacritic y su fecha de lanzamiento. "
    "Fuente: [RAWG](https://rawg.io/) — los datos se muestran con atribución, como pide su plan gratuito."
)

# ---------- Token: del secrets, nunca del código ----------
try:
    TOKEN = st.secrets["mi_token"]
except Exception:
    st.error(
        "Falta el token. Crea el archivo `.streamlit/secrets.toml` con "
        '`mi_token = "tu-token-de-RAWG"` o pégalo en Secrets de Streamlit Cloud. '
        "Sin token la app no puede consultar la API."
    )
    st.stop()

if not TOKEN or TOKEN.strip() in ("", "AQUI_VA_TU_TOKEN"):
    st.error(
        "El token está vacío o sigue siendo el valor de ejemplo. "
        "Pon tu token real de RAWG en `.streamlit/secrets.toml` (local) "
        "o en Secrets de Streamlit Cloud (publicado)."
    )
    st.stop()

# ---------- Consulta a la API (con caché) ----------
@st.cache_data(ttl=3600, show_spinner=False)
def cargar_datos(token):
    """Descarga 6 páginas x 40 juegos = 240 registros y los limpia."""
    registros = []
    for pagina in range(1, 7):
        url = "https://api.rawg.io/api/games"
        params = {
            "key": token,
            "page": pagina,
            "page_size": 40,
            "ordering": "-added",  # los más guardados por la comunidad: muestra variada
        }
        resp = requests.get(url, params=params, timeout=20)
        if resp.status_code in (401, 403):
            raise ValueError(
                f"La API rechazó el token (HTTP {resp.status_code}). "
                "Revisa que el token de RAWG esté bien copiado y activo."
            )
        resp.raise_for_status()
        for juego in resp.json().get("results", []):
            generos = juego.get("genres") or []
            registros.append(
                {
                    "nombre": juego.get("name"),
                    "rating": juego.get("rating"),
                    "valoraciones": juego.get("ratings_count"),
                    "metacritic": juego.get("metacritic"),
                    "horas_juego": juego.get("playtime"),
                    "lanzamiento": juego.get("released"),
                    "genero": generos[0]["name"] if generos else "Sin género",
                }
            )
    df = pd.DataFrame(registros)
    # Limpieza: sin fecha o sin rating no se puede graficar evolución ni distribución
    df = df.dropna(subset=["nombre", "rating", "lanzamiento"])
    df = df[df["rating"] > 0]
    df["lanzamiento"] = pd.to_datetime(df["lanzamiento"], errors="coerce")
    df = df.dropna(subset=["lanzamiento"])
    df = df.drop_duplicates(subset=["nombre"])
    df["anio"] = df["lanzamiento"].dt.year
    df["valoraciones"] = pd.to_numeric(df["valoraciones"], errors="coerce").fillna(0)
    df["metacritic"] = pd.to_numeric(df["metacritic"], errors="coerce")
    return df


with st.spinner("Consultando la API de RAWG…"):
    try:
        df = cargar_datos(TOKEN)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    except requests.exceptions.RequestException:
        st.error(
            "No se pudo conectar con la API de RAWG. Revisa tu conexión "
            "e inténtalo de nuevo en unos minutos."
        )
        st.stop()

if df.empty or len(df) < 200:
    st.error(
        f"La API devolvió solo {len(df)} registros limpios y se necesitan al menos 200. "
        "Inténtalo de nuevo más tarde."
    )
    st.stop()

# ---------- Filtros reales (barra lateral) ----------
st.sidebar.header("Filtros")
fecha_min, fecha_max = df["lanzamiento"].min().date(), df["lanzamiento"].max().date()
rango_fechas = st.sidebar.date_input(
    "Rango de fechas de lanzamiento",
    value=(fecha_min, fecha_max),
    min_value=fecha_min,
    max_value=fecha_max,
)
generos = sorted(df["genero"].unique())
genero_elegido = st.sidebar.multiselect(
    "Género", options=generos, default=generos,
    help="Si quitas géneros, todo el tablero cambia.",
)
rating_min = st.sidebar.slider(
    "Rating mínimo (0 a 5)", 0.0, 5.0, 0.0, 0.1,
    help="Solo juegos con al menos este rating.",
)

if len(rango_fechas) != 2:
    st.warning("Elige una fecha de inicio y una de fin.")
    st.stop()

inicio, fin = pd.to_datetime(rango_fechas[0]), pd.to_datetime(rango_fechas[1])
filtrado = df[
    (df["lanzamiento"] >= inicio)
    & (df["lanzamiento"] <= fin + pd.Timedelta(days=1))
    & (df["genero"].isin(genero_elegido))
    & (df["rating"] >= rating_min)
]

if filtrado.empty:
    st.warning(
        "No hay juegos en el rango y los filtros elegidos. "
        "Amplía las fechas, añade géneros o baja el rating mínimo."
    )
    st.stop()

st.sidebar.markdown(f"**{len(filtrado)} de {len(df)} juegos visibles** con estos filtros.")
if st.sidebar.button("Actualizar datos de la API"):
    st.cache_data.clear()
    st.rerun()

# ---------- Indicadores ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Juegos visibles", f"{len(filtrado):,}")
c2.metric("Rating promedio (0 a 5)", f"{filtrado['rating'].mean():.2f}")
c3.metric("Metacritic promedio (0 a 100)", f"{filtrado['metacritic'].mean():.1f}")
c4.metric("Valoraciones totales", f"{int(filtrado['valoraciones'].sum()):,}")

st.caption(
    f"Base: {len(df)} juegos limpios de RAWG "
    f"({fecha_min} a {fecha_max}). Los filtros de la izquierda cambian "
    "las tarjetas, las gráficas y la tabla."
)

# ---------- Gráfica 1 · Distribución ----------
st.subheader("El rating se concentra en valores altos, con pocos juegos mal valorados")
fig1 = px.histogram(
    filtrado, x="rating", nbins=20,
    color_discrete_sequence=[AZUL],
    labels={"rating": "Rating (0 a 5)", "count": "Número de juegos"},
)
fig1.update_layout(xaxis_title="Rating (0 a 5)", yaxis_title="Número de juegos")
st.plotly_chart(fig1, use_container_width=True)
st.markdown(
    "Pregunta: **distribución** — ¿cómo se reparten los valores? "
    "La mayoría de estos juegos populares está por arriba de 3.5, "
    "así que un rating bajo aquí es la excepción, no la norma."
)

# ---------- Gráfica 2 · Comparación ----------
st.subheader("No todos los géneros gustan igual: unos promedian más rating que otros")
por_genero = (
    filtrado.groupby("genero", as_index=False)
    .agg(rating_promedio=("rating", "mean"), juegos=("nombre", "count"))
    .query("juegos >= 3")
    .sort_values("rating_promedio", ascending=True)
    .tail(10)
)
fig2 = px.bar(
    por_genero, x="rating_promedio", y="genero", orientation="h",
    color_discrete_sequence=[AZUL],
    labels={"rating_promedio": "Rating promedio (0 a 5)", "genero": "Género"},
    hover_data={"juegos": True},
)
fig2.update_layout(xaxis_title="Rating promedio (0 a 5)", yaxis_title="Género")
st.plotly_chart(fig2, use_container_width=True)
st.markdown(
    "Pregunta: **comparación** — ¿qué grupo tiene más? "
    "Se muestran solo géneros con al menos 3 juegos visibles, "
    "para que un solo juego no distorsione el promedio."
)

# ---------- Gráfica 3 · Relación ----------
st.subheader("Más valoraciones no garantizan mejor rating")
fig3 = px.scatter(
    filtrado, x="valoraciones", y="rating",
    hover_name="nombre", hover_data={"genero": True, "metacritic": True},
    color_discrete_sequence=[AZUL], opacity=0.7,
    labels={"valoraciones": "Número de valoraciones", "rating": "Rating (0 a 5)"},
)
fig3.update_xaxes(type="log", title="Número de valoraciones (escala logarítmica)")
fig3.update_yaxes(title="Rating (0 a 5)")
st.plotly_chart(fig3, use_container_width=True)
st.markdown(
    "Pregunta: **relación** — ¿estas dos variables se mueven juntas? "
    "El eje X es logarítmico porque las valoraciones van de decenas a cientos de miles. "
    "Hay juegos muy votados con rating medio y juegos poco votados con rating alto."
)

# ---------- Gráfica 4 · Evolución ----------
st.subheader("Los lanzamientos se concentran en los últimos años")
por_anio = (
    filtrado.groupby("anio", as_index=False)
    .agg(juegos=("nombre", "count"), rating_promedio=("rating", "mean"))
    .sort_values("anio")
)
fig4 = px.line(
    por_anio, x="anio", y="juegos", markers=True,
    color_discrete_sequence=[AZUL],
    labels={"anio": "Año de lanzamiento", "juegos": "Número de juegos"},
)
fig4.update_layout(xaxis_title="Año de lanzamiento", yaxis_title="Número de juegos")
st.plotly_chart(fig4, use_container_width=True)
st.markdown(
    "Pregunta: **evolución** — ¿cómo cambió esto con el tiempo? "
    "La muestra son los juegos más guardados por la comunidad, "
    "por eso pesan más los años recientes que los clásicos."
)

# ---------- Tabla ----------
with st.expander("Ver los juegos de la selección"):
    st.dataframe(
        filtrado.sort_values("rating", ascending=False)[
            ["nombre", "genero", "rating", "valoraciones", "metacritic", "lanzamiento"]
        ],
        use_container_width=True,
    )
st.caption("Datos: RAWG Video Games Database API · https://rawg.io/apidocs")
