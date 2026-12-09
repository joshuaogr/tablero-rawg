# Tablero RAWG — Videojuegos populares

Tablero en Streamlit que consume la RAWG Video Games Database API.
UPV Querétaro · Herramientas de Visualización · IDIA224 · Unidad III

## 1. Conseguir el token (2 minutos, gratis, sin tarjeta)

1. Entra a https://rawg.io/apidocs
2. Crea cuenta o entra con Google/GitHub.
3. Pulsa **Get API Key**, llena el formulario y copia la llave.
4. No la pegues en ningún archivo que se suba a GitHub.

## 2. Probar en tu computadora

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
```

Edita `.streamlit/secrets.toml` (ese archivo NO se sube):

```toml
mi_token = "tu-token-real-de-RAWG"
```

```bash
streamlit run app.py
```

## 3. Subir a GitHub (repositorio PÚBLICO)

Sube solo: `app.py`, `requirements.txt`, `.gitignore`,
`secrets.toml.ejemplo` y este `README.md`.

**Nunca subas** `.streamlit/secrets.toml`, `venv/` ni `*.csv`.
El `.gitignore` ya los excluye. Si alguna vez subiste un token,
bórralo de GitHub, **revócalo en RAWG y pide uno nuevo**: borrar
el archivo no quita el historial de git.

## 4. Publicar en Streamlit Cloud

1. Entra a https://share.streamlit.io y entra con GitHub.
2. **Create app** → elige repositorio, rama `main` y archivo `app.py`.
3. En **Advanced settings → Secrets** pega exactamente:
   ```toml
   mi_token = "tu-token-real-de-RAWG"
   ```
4. **Deploy** y espera a que abra.
5. Ábrelo desde el celular **con datos móviles, no con wifi**.

## Qué muestra el tablero

- Filtros reales: rango de fechas de lanzamiento, género y rating mínimo.
- 4 tarjetas: juegos visibles, rating promedio, Metacritic promedio, valoraciones totales.
- 4 gráficas: distribución del rating, comparación por género,
  relación valoraciones vs. rating, evolución de lanzamientos por año.
- La consulta a la API usa `@st.cache_data` (1 hora).

Datos: [RAWG](https://rawg.io/apidocs) · Plan gratuito: 20 000 peticiones/mes.
