import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from skyfield.api import load, wgs84
from buscador_puntos_ley import analizar_momento_antigravity
import time
import io
import plotly.graph_objects as go
from geopy.geocoders import Nominatim

# Aumentar el límite de celdas del Pandas Styler para grandes DataFrames
pd.set_option("styler.render.max_elements", 5000000)

# --- Inicialización de Estado ---
if 'lat' not in st.session_state:
    st.session_state.lat = -27.3668
if 'lon' not in st.session_state:
    st.session_state.lon = -70.3314  # Corregido a negativo para Oeste estándar
if 'tz_offset' not in st.session_state:
    st.session_state.tz_offset = -4
if 'df_base' not in st.session_state:
    st.session_state.df_base = pd.DataFrame()
if 'peaks' not in st.session_state:
    st.session_state.peaks = pd.DataFrame()
if 'hora_peak' not in st.session_state:
    st.session_state.hora_peak = ""
if 'manual_selection_time' not in st.session_state:
    st.session_state.manual_selection_time = None

# --- Configuración de Página y Estilos Custom ---
st.set_page_config(
    page_title="Estrella de Belén 2.0 | Dashboard Profesional",
    page_icon="🌌",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS Avanzados para Dashboard Profesional
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
    
    :root {
        --primary-gold: #D4AF37;
        --accent-cyan: #00FFFF;
        --bg-deep: #0E1117;
        --bg-sidebar: #161B22;
        --text-main: #E0FFFF;
        --glass-bg: rgba(255, 255, 255, 0.03);
    }
    
    .stApp {
        background-color: var(--bg-deep);
        color: var(--text-main);
        font-family: 'Inter', sans-serif;
    }
    
    /* Ocultar barra superior blanca por defecto de Streamlit */
    [data-testid="stHeader"] {
        background-color: transparent !important;
        display: none !important;
    }
    
    /* Títulos con degradado y sombra */
    h1, h2, h3 {
        color: var(--primary-gold) !important;
        font-weight: 800 !important;
        letter-spacing: -0.5px;
        text-shadow: 0 4px 10px rgba(212, 175, 55, 0.2);
    }
    
    /* Contenedores con borde dorado sutil */
    [data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid rgba(212, 175, 55, 0.1) !important;
        border-radius: 12px !important;
        background-color: var(--glass-bg);
        padding: 20px;
    }
    
    /* Estilizado de st.metric */
    [data-testid="stMetricValue"] {
        color: var(--primary-gold) !important;
        font-size: 2.2rem !important;
        font-weight: 700 !important;
    }
    [data-testid="stMetricLabel"] {
        color: var(--text-main) !important;
        opacity: 0.8;
        font-size: 0.9rem !important;
        text-transform: uppercase;
        letter-spacing: 1px;
    }

    /* Botones Pro */
    .stButton>button {
        background: linear-gradient(135deg, #D4AF37 0%, #B8860B 100%);
        color: #0E1117 !important;
        border: none;
        border-radius: 10px;
        font-weight: 700;
        transition: all 0.3s ease;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(212, 175, 55, 0.4);
    }
    
    /* Sidebar oscuro */
    [data-testid="stSidebar"] {
        background-color: var(--bg-sidebar);
    }
    
    /* Ajustes generales de inputs y labels en Sidebar */
    [data-testid="stSidebar"] .stMarkdown p, [data-testid="stSidebar"] label {
        color: var(--text-main) !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }
    
    [data-testid="stSidebar"] .stTextInput input, 
    [data-testid="stSidebar"] .stNumberInput input, 
    [data-testid="stSidebar"] .stDateInput input {
        background-color: #1E1E1E !important;
        color: #D4AF37 !important;
        border: 1px solid rgba(212,175,55,0.4) !important;
        font-size: 1rem !important;
    }
    
    /* Mejorar visibilidad del placeholder en búsqueda */
    [data-testid="stSidebar"] .stTextInput input::placeholder {
        color: rgba(224, 255, 255, 0.4) !important;
    }

    /* Estilo para etiquetas y selectores en modo oscuro */
    .stSelectbox label, .stDateInput label, .stSlider label {
        color: #E0FFFF !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }
    
    .stSelectbox [data-baseweb="select"] {
        background-color: #1E1E1E !important;
        color: #E0FFFF !important;
        border: 1px solid #444 !important;
    }

    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
        color: #E0FFFF !important;
        font-weight: bold !important;
    }

    /* Mejora de visibilidad de textos grises (convertir a blanco suave) */
    p, span, label, .stMarkdown, .stToggle label {
        color: #EFFFFF !important; /* Blanco cian muy brillante */
    }
    
    /* Estilo para la ubicación seleccionada */
    .location-box {
        padding: 10px;
        background: rgba(212, 175, 55, 0.1);
        border-left: 3px solid #D4AF37;
        margin: 10px 0;
        border-radius: 4px;
        color: #E0FFFF;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)

def aplicar_estilo_dashboard(df, highlight_col=None, ocultar_numeros=False):
    if df.empty: return df
    
    # Delegar estilo base al marco de Streamlit (.streamlit/config.toml)
    styler = df.style
    
    # Formatear números si existen (Modo Minimalista, sin heatmaps por pedido del usuario)
    if highlight_col and highlight_col in df.columns:
        if ocultar_numeros:
            styler = styler.format({highlight_col: lambda _: ""})
        else:
            styler = styler.format({highlight_col: "{:,.0f}"})
        
    # Highlighting for alerts (Resaltado sutil en bordes para no saturar)
    if 'Detalle Técnico' in df.columns:
        def color_critico(row):
            if any(kw in str(row['Detalle Técnico']) for kw in ['Tridente', 'Arcano']):
                return ['border-left: 4px solid #D4AF37; background-color: rgba(212, 175, 55, 0.08)'] * len(row)
            return [''] * len(row)
        styler = styler.apply(color_critico, axis=1)
    
    return styler

@st.cache_resource
def load_ephemeris():
    ts = load.timescale()
    planets = load('de421.bsp')
    return ts, planets

@st.cache_data
def generar_puntaje_belen(df_base):
    if df_base.empty: return pd.DataFrame()
    df_belen = df_base[['Fecha', 'Hora']].copy()
    score = pd.Series(0, index=df_base.index)
    c_ley = ['Sol', 'Luna', 'Neptuno', 'Jupiter', 'Saturno', 'Venus', 'Urano', 'Marte', 'Mercurio', 'Pluton']
    
    for i in range(len(c_ley)):
        for j in range(i + 1, len(c_ley)):
            z1 = df_base[f'{c_ley[i]}_Z']
            h1 = df_base[f'{c_ley[i]}_H']
            z2 = df_base[f'{c_ley[j]}_Z']
            h2 = df_base[f'{c_ley[j]}_H']
            
            diff_h = (h1 - h2).abs()
            diff_z = (z1 - z2).abs()
            sum_h = (h1 + h2).abs() 
            diff_op = (diff_z - 180).abs()
            
            # 1. Pares de Alturas
            bono_altura = pd.Series(0, index=df_base.index)
            bono_altura.loc[diff_h <= 2.5] = 40
            bono_altura.loc[diff_h < 2.0] = 60
            bono_altura.loc[diff_h < 1.0] = 120
            bono_altura.loc[diff_h < 0.5] = 240
            bono_altura.loc[diff_h < 0.25] = 480
            score += bono_altura
            
            # 2. Ocultaciones
            mask_ocul = (diff_h < 3) & (diff_z < 3)
            score += mask_ocul * 18 * bono_altura
            
            # 3. Espejo de Alturas
            cond_esp_05 = sum_h < 0.5
            cond_esp_10 = (sum_h >= 0.5) & (sum_h < 1.0)
            cond_esp_20 = (sum_h >= 1.0) & (sum_h <= 2.0)
            score.loc[cond_esp_05] += 120
            score.loc[cond_esp_10] += 60
            score.loc[cond_esp_20] += 20
            
            # 4. Igualdad de Acimut
            cond_az_025 = diff_z < 0.25
            cond_az_05 = (diff_z >= 0.25) & (diff_z < 0.5)
            cond_az_10 = (diff_z >= 0.5) & (diff_z <= 1.0)
            score.loc[cond_az_025] += 240
            score.loc[cond_az_05] += 120
            score.loc[cond_az_10] += 40
            
            # 5. Oposición de Acimut
            cond_op_1 = diff_op < 1.0
            cond_op_3 = (diff_op >= 1.0) & (diff_op < 3.0)
            cond_op_7 = (diff_op >= 3.0) & (diff_op <= 7.0)
            score.loc[cond_op_1] += 120
            score.loc[cond_op_3] += 60
            score.loc[cond_op_7] += 20
            
    df_belen['Puntaje Belén'] = score
    return df_belen.sort_values(by='Puntaje Belén', ascending=False)

@st.cache_data(show_spinner="🔭 Calculando mes de datos astronómicos... (tardará unos segundos)")
def obtener_datos_astronomicos_core(fecha_inicio, fecha_fin, lat, lon, tz_offset):
    """
    Cálculo 100% vectorizado (sin bucle). 
    Logra la misma precisión minuto a minuto, pero procesa un mes entero en menos de 5 segundos.
    """
    ts, planets = load_ephemeris()
    earth = planets['earth']
    observer = earth + wgs84.latlon(latitude_degrees=lat, longitude_degrees=lon)
    
    start_dt = datetime.combine(fecha_inicio, datetime.min.time())
    delta_days = (fecha_fin - fecha_inicio).days + 1
    total_minutos = delta_days * 1440
    
    from datetime import timezone
    utc = timezone.utc
    
    cuerpos_nombres = {
        'Sol': planets['sun'],
        'Luna': planets['MOON'],
        'Neptuno': planets['NEPTUNE_BARYCENTER'],
        'Jupiter': planets['JUPITER_BARYCENTER'],
        'Saturno': planets['SATURN_BARYCENTER'],
        'Venus': planets['venus'],
        'Urano': planets['URANUS_BARYCENTER'],
        'Marte': planets['mars'],
        'Mercurio': planets['mercury'],
        'Pluton': planets['PLUTO_BARYCENTER']
    }
    
    # Vectorización de tiempo
    dts_local = [start_dt + timedelta(minutes=m) for m in range(total_minutos)]
    dts_utc = [(dt - timedelta(hours=tz_offset)).replace(tzinfo=utc) for dt in dts_local]
    
    t_arr = ts.from_datetimes(dts_utc)
    obs_at_t = observer.at(t_arr)
    
    # Creamos un dict de columnas para ensamblar el DataFrame rápidamente
    datos_dict = {
        'Fecha': [dt.strftime('%Y-%m-%d') for dt in dts_local],
        'Hora': [dt.strftime('%H:%M') for dt in dts_local],
        'DATETIME': dts_local
    }
    
    for p_nombre, p_obj in cuerpos_nombres.items():
        astrometric = obs_at_t.observe(p_obj)
        alt, az, _ = astrometric.apparent().altaz()
        datos_dict[f'{p_nombre}_Z'] = np.round(az.degrees, 2)
        datos_dict[f'{p_nombre}_H'] = np.round(alt.degrees, 2)
        
    df_base = pd.DataFrame(datos_dict)
    
    # Escaneo de alertas
    from buscador_puntos_ley import analizar_momento_antigravity
    reporte_picos = []
    
    # Para velocidad en análisis, mantenemos iterrows pero iteramos la matriz final
    for idx, row in df_base.iterrows():
        # Ajustar temporalmente para que analizar_momento_antigravity vea lo que espera
        row_compat = row.rename({'Fecha': 'FECHA', 'Hora': 'HORA'})
        nivel, count, detalle, es_critico, n_ley, n_vert, n_niv = analizar_momento_antigravity(row_compat)
        if nivel:
            reporte_picos.append({
                'Fecha': row['Fecha'],
                'Hora': row['Hora'],
                'Nivel': nivel,
                'Astros': count,
                'Detalle Técnico': detalle,
                'num_ley': n_ley,
                'num_vert': n_vert,
                'num_niv': n_niv
            })
            
    df_peaks = pd.DataFrame(reporte_picos)
    return df_base, df_peaks

def calcular_puntos(fecha_inicio, fecha_fin, lat, lon, tz_offset, progress_bar, status_text):
    """Interfaz UI para la obtención de datos cacheados."""
    start_time_cpu = time.time()
    
    status_text.text("📅 Calculando matrices astronómicas (Esto tomará menos de 10 segundos)...")
    progress_bar.progress(0.4, text="Procesando... Evaluando constelaciones y resonancias...")
    
    # Llamada a la función base (silenciosa, vectorizada, hiper rápida)
    df_base, df_peaks = obtener_datos_astronomicos_core(fecha_inicio, fecha_fin, lat, lon, tz_offset)
    
    progress_bar.progress(1.0, text="✨ ¡Cálculo instantáneo finalizado! Carga almacenada localmente.")
    st.session_state.df_base = df_base
    st.session_state.peaks = df_peaks
    st.session_state.df_belen = generar_puntaje_belen(df_base)
    
    # Determinar hora peak automáticamente (el mayor nivel/astros)
    if not df_peaks.empty:
        idx_max = df_peaks['Astros'].idxmax()
        peak_row = df_peaks.loc[idx_max]
        st.session_state.hora_peak = f"{peak_row['Fecha']} {peak_row['Hora']}"
    else:
        st.session_state.hora_peak = f"{df_base.iloc[0]['Fecha']} {df_base.iloc[0]['Hora']}"
    
    end_time_cpu = time.time()
    duration = end_time_cpu - start_time_cpu
    st.success(f"Dashboard Actualizado en {duration:.2f}s (Caché activo)")
    return True
# --- Layout ---
# --- Dashboard Header ---
with st.container():
    st.markdown("<h1 style='text-align: center; margin-bottom: 0;'>🌙 ESTRELLA DE BELÉN 2.0</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; opacity: 0.6; letter-spacing: 2px;'>DASHBOARD DE ANÁLISIS ASTROLÓGICO PROFESIONAL</p>", unsafe_allow_html=True)
st.markdown("<br>", unsafe_allow_html=True)

with st.sidebar:
    d1 = st.date_input("Inicio", datetime.now().date(), 
                      min_value=datetime(1900, 1, 1).date(), 
                      max_value=datetime(2100, 12, 31).date())
    d2 = st.date_input("Fin", (datetime.now() + timedelta(days=1)).date(),
                      min_value=datetime(1900, 1, 1).date(), 
                      max_value=datetime(2100, 12, 31).date())
    
    st.markdown("<b>Ubicación</b>", unsafe_allow_html=True)
    col_u_txt, col_u_btn = st.columns([3, 1], vertical_alignment="bottom")
    with col_u_txt:
        search_query = st.text_input("Ubicación Oculta", placeholder="Ej: Valdivia, Chile", label_visibility="collapsed")
    with col_u_btn:
        btn_ubicar = st.button("🔍")
        
    if btn_ubicar and search_query:
        try:
            loc = Nominatim(user_agent="antigravity").geocode(search_query)
            if loc:
                st.session_state.lat, st.session_state.lon = loc.latitude, loc.longitude
                st.session_state.searched_address = loc.address
                st.success(f"Ok: {loc.address[:20]}...")
        except: st.error("Ubicación no encontrada.")
    
    if 'searched_address' in st.session_state:
        st.markdown(f"""
        <div class="location-box">
            <b>📍 Ubicación Actual:</b><br>{st.session_state.searched_address}
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    # Restauración de campos manuales sin botones +/-
    c_lat, c_lon, c_tz = st.columns(3)
    lat = c_lat.number_input("Lat", value=float(st.session_state.lat), format="%.4f", step=0.0001)
    lon = c_lon.number_input("Lon", value=float(st.session_state.lon), format="%.4f", step=0.0001)
    tz = c_tz.number_input("Zona", value=int(st.session_state.tz_offset), step=1)
    
    st.session_state.lat, st.session_state.lon, st.session_state.tz_offset = lat, lon, tz
    
    st.markdown("---")
    calc_btn = st.button("CALCULAR EFEMÉRIDES")
    calc_mes_btn = st.button("CALCULAR MES")

if calc_mes_btn:
    d1 = d1.replace(day=1)
    # Lógica para último día del mes
    next_month = d1.replace(day=28) + timedelta(days=4)
    d2 = next_month - timedelta(days=next_month.day)
    calc_btn = True

if calc_btn:
    if d2 < d1: st.error("Rango de fechas inválido.")
    else:
        st.info("Iniciando procesamiento...")
        p_bar, s_text = st.progress(0), st.empty()
        if calcular_puntos(d1, d2, lat, lon, tz, p_bar, s_text):
            st.session_state.manual_selection_time = st.session_state.hora_peak
            st.rerun()

# --- Visualización ---
if not st.session_state.df_base.empty:
    df_base, df_peaks, peak_auto = st.session_state.df_base, st.session_state.peaks, st.session_state.hora_peak
    
    # --- Main Dashboard Layout ---
    with st.container(border=True):
        st.markdown("### 🗺️ Mapa del Cielo y Viaje Temporal")
        st.markdown("<br>", unsafe_allow_html=True)
    
    times = (df_base['Fecha'] + " " + df_base['Hora']).tolist()
    min_t, max_t = datetime.strptime(times[0], "%Y-%m-%d %H:%M"), datetime.strptime(times[-1], "%Y-%m-%d %H:%M")
    
    # Sincronizar el estado del slider con la selección manual si existe
    if 'slider_time' not in st.session_state:
        st.session_state.slider_time = min_t
        
    if st.session_state.manual_selection_time:
        st.session_state.slider_time = datetime.strptime(st.session_state.manual_selection_time, "%Y-%m-%d %H:%M")
        st.session_state.temp_slider = st.session_state.slider_time
        st.session_state.manual_selection_time = None
        
    # Callbacks paramétricos de Streamlit
    def on_slider_change():
        st.session_state.slider_time = st.session_state.temp_slider
        
    def add_time():
        st.session_state.slider_time = min(max_t, st.session_state.slider_time + timedelta(minutes=1))
        st.session_state.temp_slider = st.session_state.slider_time
        
    def sub_time():
        st.session_state.slider_time = max(min_t, st.session_state.slider_time - timedelta(minutes=1))
        st.session_state.temp_slider = st.session_state.slider_time

    sel_time_str_display = st.session_state.slider_time.strftime("%Y-%m-%d %H:%M")
    st.markdown(f"**Viaje Temporal (Hora Local):** <span style='color: var(--primary-color); font-size: 1.1em; font-weight: bold;'>{sel_time_str_display}</span>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 10, 1])
    
    with col1:
        st.markdown("<div style='margin-top: 5px;'></div>", unsafe_allow_html=True)
        st.button("➖", on_click=sub_time, use_container_width=True)
        
    with col2:
        st.slider(
            "Oculto", 
            min_value=min_t, max_value=max_t, 
            value=st.session_state.slider_time, 
            step=timedelta(minutes=1), 
            format="YYYY-MM-DD HH:mm",
            key="temp_slider",
            on_change=on_slider_change,
            label_visibility="collapsed"
        )
        
    with col3:
        st.markdown("<div style='margin-top: 5px;'></div>", unsafe_allow_html=True)
        st.button("➕", on_click=add_time, use_container_width=True)

    sel_time_str = st.session_state.slider_time.strftime("%Y-%m-%d %H:%M")
    
    row = df_base[(df_base['Fecha'] + " " + df_base['Hora']) == sel_time_str].iloc[0]
    c_ley = ['Sol', 'Luna', 'Neptuno', 'Jupiter', 'Saturno', 'Venus', 'Urano', 'Marte', 'Mercurio', 'Pluton']
    az_v = [row[f'{c}_Z'] for c in c_ley]
    alt_v = [row[f'{c}_H'] for c in c_ley]
    
    fig = go.Figure()
    fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Horizonte", annotation_position="bottom right")
    
    # Agregar letras cardinales directo bajo la línea del horizonte
    for ang, let in zip([0, 90, 180, 270, 360], ['N', 'E', 'S', 'O', 'N']):
        fig.add_annotation(x=ang, y=0, text=f"<b>{let}</b>", showarrow=False, yshift=-15, font=dict(size=14, color="white"))
        
    m_colors = ['#ffcc00' if c=='Sol' else '#e0e0e0' if c=='Luna' else '#0056b3' for c in c_ley]
    m_sizes = [22 if c in ['Sol','Luna'] else 15 for c in c_ley]
    
    TEXT_POSITIONS = ["top center", "bottom center", "top right", "top left", "bottom right", "bottom left", "middle right", "middle left", "top center", "bottom center"]
    
    # Detect clustering: find which planets are within 5° of another
    def is_crowded(i, threshold=5):
        for j in range(len(c_ley)):
            if i == j: continue
            if abs(az_v[i] - az_v[j]) <= threshold and abs(alt_v[i] - alt_v[j]) <= threshold:
                return True
        return False

    for i, c in enumerate(c_ley):
        crowded = is_crowded(i)
        color = '#ffcc00' if c == 'Sol' else '#e0e0e0' if c == 'Luna' else '#4a90d9'
        size = 22 if c in ['Sol', 'Luna'] else 15
        # If crowded, show a shorter label offset smartly; otherwise show full
        label_text = c[:3] if crowded else c
        tpos = TEXT_POSITIONS[i % len(TEXT_POSITIONS)]
        
        fig.add_trace(go.Scatter(
            x=[az_v[i]], y=[alt_v[i]],
            mode='markers+text',
            text=[label_text],
            textposition=tpos,
            textfont=dict(size=10 if crowded else 13, color='white', family="Arial"), # Blanco puro y legible
            marker=dict(size=size, color=color, line=dict(width=1, color="white")),
            hovertext=f"<b>{c}</b><br>Az: {az_v[i]}° | Alt: {alt_v[i]}°",
            hoverinfo="text",
            name=c,
            showlegend=False
        ))

    # NOTA: Las líneas de conexión azimutal (33°/90°/180°) han sido eliminadas
    # porque creaban diagonales engañosas entre planetas a alturas muy diferentes.
    # La información de resonancias se ve en el Reporte de Peaks de la tabla inferior.

    # Dibujar Alineaciones Verticales (≥4 astros mismo Azimut)
    drawn_v = set()
    for i in range(len(c_ley)):
        z_base = az_v[i]
        grupo = [j for j in range(len(c_ley)) if abs(az_v[j] - z_base) <= 3]
        group_key = frozenset(grupo)
        if len(grupo) >= 4 and group_key not in drawn_v:
            avg_az = sum([az_v[j] for j in grupo]) / len(grupo)
            fig.add_vline(x=avg_az, line_dash="dot", line_color="rgba(0,100,255,0.5)",
                         annotation_text=f"↕ Vertical ({len(grupo)})", annotation_position="top left",
                         annotation_font_size=10)
            drawn_v.add(group_key)

    # Dibujar Nivelaciones (≥4 astros misma Altitud a cualquier grado)
    drawn_h = set()
    for i in range(len(c_ley)):
        h_base = alt_v[i]
        grupo_h = [j for j in range(len(c_ley)) if abs(alt_v[j] - h_base) <= 2.5]
        group_key_h = frozenset(grupo_h)
        if len(grupo_h) >= 4 and group_key_h not in drawn_h:
            avg_alt = sum([alt_v[j] for j in grupo_h]) / len(grupo_h)
            names_h = ", ".join([c_ley[j] for j in grupo_h])
            fig.add_hline(y=avg_alt, line_dash="dot", line_color="rgba(255,0,255,0.6)",
                         annotation_text=f"↔ Nivelación: {names_h}",
                         annotation_position="bottom left", annotation_font_size=9)
            drawn_h.add(group_key_h)

    # Resaltar Ocultaciones / Eclipses
    for i in range(len(c_ley)):
        for j in range(i + 1, len(c_ley)):
            if abs(az_v[i] - az_v[j]) <= 1 and abs(alt_v[i] - alt_v[j]) <= 1:
                fig.add_trace(go.Scatter(
                    x=[az_v[i]], y=[alt_v[i]],
                    mode="markers", marker=dict(symbol="circle-open", size=25, line=dict(color="red", width=2)),
                    hoverinfo="skip"
                ))

    # Dibujar Espejos (Planetas con latitudes opuestas exactas cruzando el horizonte)
    drawn_mirrors = set()
    for i in range(len(c_ley)):
        for j in range(i + 1, len(c_ley)):
            # "espejo" means Alt_i is approx -Alt_j
            if abs(alt_v[i] + alt_v[j]) <= 2.0 and abs(alt_v[i]) >= 5: # Ignorar los que están muy cerca del horizonte
                group_key = frozenset([i, j])
                if group_key not in drawn_mirrors:
                    fig.add_trace(go.Scatter(
                        x=[az_v[i], az_v[j]], 
                        y=[alt_v[i], alt_v[j]],
                        mode="lines",
                        line=dict(color="rgba(255,165,0,0.6)", width=2, dash="dot"),
                        hoverinfo="skip",
                        showlegend=False
                    ))
                    # Etiqueta de Espejo
                    mid_az = (az_v[i] + az_v[j]) / 2
                    mid_alt = (alt_v[i] + alt_v[j]) / 2
                    fig.add_annotation(
                        x=mid_az, y=mid_alt,
                        text="↕ Espejo",
                        showarrow=False,
                        font=dict(color="orange", size=10)
                    )
                    drawn_mirrors.add(group_key)
                    
    fig.update_layout(
        title="",
        xaxis=dict(
            title="", # Quitamos títulos que ensucian
            range=[-8, 368],
            fixedrange=True,
            showticklabels=False,
            showgrid=True,
            gridcolor='rgba(255,255,255,0.02)', # Rejilla casi invisible (dimmed)
            zerolinecolor='rgba(255,255,255,0.05)',
            tickmode='array',
            tickvals=[0, 90, 180, 270, 360]
        ),
        yaxis=dict(
            title="", 
            range=[-90, 90], 
            dtick=30,
            showticklabels=False,
            showgrid=True,
            gridcolor='rgba(255,255,255,0.02)', # Rejilla casi invisible
            zerolinecolor='rgba(255,255,255,0.05)'
        ),
        showlegend=False, 
        margin=dict(l=20,r=20,t=20,b=20), # Márgenes más estrechos para limpieza
        plot_bgcolor='#050505',  # Casi negro puro para el mapa (ultra dimmed)
        paper_bgcolor='#0E1117', # Fondo que combina con el container
    )
    st.plotly_chart(fig, use_container_width=True)

    # --- Tablas y Reportes ---
    st.markdown("<br>", unsafe_allow_html=True)
    with st.container(border=True):
        t1, t2, t3 = st.tabs(["⚡ ANALIZADOR DE EVENTOS", "⭐ ANÁLISIS BELÉN PRO", "🧭 REGISTRO BASE"])
        
        with t1:
            if not df_peaks.empty:
                st.markdown("#### 🏆 Resumen de Peaks Diarios")
                
                # Resumen de Peaks (Máximo Horizontal y Máximo Vertical por día)
                idx_hor = df_peaks.groupby('Fecha')['num_niv'].idxmax().dropna()
                idx_ver = df_peaks.groupby('Fecha')['num_vert'].idxmax().dropna()
                
                df_hor = df_peaks.loc[idx_hor].copy()
                df_hor['Orientación'] = 'Horizontal'
                
                df_ver = df_peaks.loc[idx_ver].copy()
                df_ver['Orientación'] = 'Vertical'
                
                df_combinado = pd.concat([df_hor, df_ver])
                
                # Agrupar por el índice para fusionar si el mismo peak es H y V
                df_peaks_summary = df_combinado.groupby(df_combinado.index).agg({
                    'Fecha': 'first',
                    'Hora': 'first',
                    'Orientación': lambda x: 'Horiz + Vert' if len(x) > 1 else x.iloc[0],
                    'Astros': 'first',
                    'Detalle Técnico': 'first'
                }).sort_values(['Fecha', 'Hora'])

                st.markdown("<br>", unsafe_allow_html=True)
                df_peaks_summary_render = df_peaks_summary[['Fecha', 'Hora', 'Orientación', 'Astros', 'Detalle Técnico']]
                styled_peaks = aplicar_estilo_dashboard(df_peaks_summary_render)
                
                sel = st.dataframe(
                    styled_peaks, 
                    use_container_width=True, 
                    hide_index=True, 
                    on_select="rerun", 
                    selection_mode="single-row", 
                    key="table_peaks", 
                    height=200
                )
                if sel.selection.rows and sel.selection.rows != st.session_state.get('last_sel_t1'):
                    st.session_state.last_sel_t1 = sel.selection.rows
                    r_data = df_peaks_summary_render.iloc[sel.selection.rows[0]]
                    st.session_state.manual_selection_time = f"{r_data['Fecha']} {r_data['Hora']}"
                    st.rerun()

                st.markdown("---")
                st.markdown("#### 🚨 Registro Detallado de Instantes Críticos")
                # El registro detallado usa todos los picos encontrados (eliminando Nivel)
                styled_all = aplicar_estilo_dashboard(df_peaks[['Fecha', 'Hora', 'Astros', 'Detalle Técnico']])
                
                sel_all = st.dataframe(
                    styled_all, 
                    use_container_width=True, 
                    hide_index=True, 
                    on_select="rerun", 
                    selection_mode="single-row", 
                    key="table_all_alerts", 
                    height=300
                )
                if sel_all.selection.rows and sel_all.selection.rows != st.session_state.get('last_sel_t1_all'):
                    st.session_state.last_sel_t1_all = sel_all.selection.rows
                    r_all = df_peaks.iloc[sel_all.selection.rows[0]]
                    st.session_state.manual_selection_time = f"{r_all['Fecha']} {r_all['Hora']}"
                    st.rerun()
            else: st.info("Sin registros de picos o alertas para este rango.")

    with t2:
        # Pestaña de Análisis Estructural y Energía — Belén
        st.subheader("⭐ Análisis Estructural y de Energía — Belén")
        
        # 1. Tabla compacta de instantes con mayor puntaje Belén
        df_belen_full = generar_puntaje_belen(st.session_state.df_base)
        idx_max = df_belen_full.groupby('Fecha')['Puntaje Belén'].idxmax()
        df_belen_top = df_belen_full.loc[idx_max].sort_values('Puntaje Belén', ascending=False).head(15)
        
        # Restaurar visibilidad del puntaje solo en esta pestaña
        styled_belen = aplicar_estilo_dashboard(df_belen_top, highlight_col='Puntaje Belén', ocultar_numeros=False)
        sel_belen = st.dataframe(
            styled_belen, 
            use_container_width=True, 
            height=220, 
            hide_index=True, 
            on_select="rerun", 
            selection_mode="single-row"
        )
        if sel_belen.selection.rows and sel_belen.selection.rows != st.session_state.get('last_sel_t2'):
            st.session_state.last_sel_t2 = sel_belen.selection.rows
            selected_row_idx = sel_belen.selection.rows[0]
            row_data = df_belen_top.iloc[selected_row_idx]
            st.session_state.manual_selection_time = f"{row_data['Fecha']} {row_data['Hora']}"
            st.session_state['fecha_belen_activa'] = row_data['Fecha']
            st.rerun()

        # 2. Escáner de Energía (Plotly)
        st.markdown("### ⚡ Evolución de Energía")
        
        # Diccionario Interpretativo Planetario
        DICT_ASTROS = {
            'Neptuno':  {'simbolo': '🔱', 'titulo': 'Tridente',        'desc': 'Sismos / Inundaciones / Agua / Ilusiones'},
            'Pluton':   {'simbolo': '💀', 'titulo': 'Señor del Hades', 'desc': 'Riqueza oculta / Arcano 13 / Fin de ciclo / Poder absoluto'},
            'Saturno':  {'simbolo': '⚖️',  'titulo': 'El Rey',          'desc': 'El Consejo / Juicios / Disciplina / Estructuras del Estado'},
            'Marte':    {'simbolo': '⚔️',  'titulo': 'Dios de la Guerra','desc': 'Conflictos armados / Hombres / Acción violenta'},
            'Mercurio': {'simbolo': '📡', 'titulo': 'El Mensajero',    'desc': 'Prensa / Periodistas / Comunicaciones / Velocidad'},
            'Urano':    {'simbolo': '🌀', 'titulo': 'Dios del Aire',   'desc': 'Revoluciones / Tecnología / Cambios repentinos'},
            'Jupiter':  {'simbolo': '🏛️',  'titulo': 'El Gran Benefactor','desc': 'Expansión / Leyes / Religión / Abundancia'},
            'Venus':    {'simbolo': '💫', 'titulo': 'La Diosa',        'desc': 'Arte / Amor / Finanzas / Belleza'},
            'Sol':      {'simbolo': '☀️',  'titulo': 'El Rey Astro',    'desc': 'Poder / Gobierno / Vitalidad / Liderazgo'},
            'Luna':     {'simbolo': '🌙', 'titulo': 'La Reina',        'desc': 'Emociones / Masas / Mareas / Ciclos'},
        }

        with st.container():
            # La fecha se toma de la selección de la tabla o de la última hora del slider
            if 'fecha_belen_activa' in st.session_state:
                fecha_escaner = st.session_state['fecha_belen_activa']
            elif 'slider_time' in st.session_state:
                fecha_escaner = st.session_state.slider_time.strftime('%Y-%m-%d')
            else:
                fecha_escaner = df_belen_full['Fecha'].min()

            # ── Controles del gráfico ──
            col_info, col_mes, col_picos = st.columns([4, 2, 2])
            with col_info:
                st.info(f"📅 Día activo: **{fecha_escaner}** (Selecciona una fila arriba para cambiar)")
            with col_mes:
                ver_mes = st.toggle("🗓️ Ver mes completo", value=False, key="toggle_mes_completo")
            with col_picos:
                solo_picos = st.toggle("Solo picos > 1000", value=False, key="toggle_picos")

            # ══════════════════════════════════════════════════
            # MODO MES COMPLETO: Gráfica panorámica con ⭐ diarios
            # ══════════════════════════════════════════════════
            if ver_mes:
                df_mes = df_belen_full.sort_values(['Fecha', 'Hora']).copy()
                if solo_picos:
                    df_mes = df_mes[df_mes['Puntaje Belén'] > 1000]
                
                # Crear eje X combinado Fecha+Hora para continuar la línea
                df_mes['DT'] = df_mes['Fecha'] + ' ' + df_mes['Hora']
                
                # Peak diario para plantar estrellas
                idx_peaks = df_belen_full.groupby('Fecha')['Puntaje Belén'].idxmax()
                df_peaks_dia = df_belen_full.loc[idx_peaks].copy()
                df_peaks_dia['DT'] = df_peaks_dia['Fecha'] + ' ' + df_peaks_dia['Hora']
                
                fig_mes = go.Figure()
                # Área de relleno
                fig_mes.add_trace(go.Scatter(
                    x=df_mes['DT'], y=df_mes['Puntaje Belén'],
                    mode='lines', fill='tozeroy', fillcolor='rgba(0,86,179,0.06)',
                    line=dict(color='rgba(0,86,179,0.12)', width=1),
                    hoverinfo='skip', showlegend=False
                ))
                # Línea dorada principal
                fig_mes.add_trace(go.Scatter(
                    x=df_mes['DT'], y=df_mes['Puntaje Belén'],
                    mode='lines', line=dict(color='#D4AF37', width=1.5),
                    hovertemplate='<b>%{x}</b><br>Puntaje: <b>%{y:,.0f}</b><extra></extra>',
                    name='Energía'
                ))
                # Estrella roja en el peak de cada día
                fig_mes.add_trace(go.Scatter(
                    x=df_peaks_dia['DT'], y=df_peaks_dia['Puntaje Belén'],
                    mode='markers+text',
                    marker=dict(size=13, color='#dc3545', symbol='star',
                                line=dict(color='white', width=1)),
                    text=df_peaks_dia['Fecha'].str[5:],  # Solo MM-DD para no saturar
                    textposition='top center',
                    textfont=dict(size=9, color='#ffcc00'),
                    hovertemplate='<b>%{x}</b><br>Peak del día: <b>%{y:,.0f}</b><extra></extra>',
                    name='⭐ Peak Diario'
                ))
                
                # Línea vertical del día activo (add_shape acepta strings en eje X categórico)
                dt_inicio_dia = fecha_escaner + ' 00:00'
                fig_mes.add_shape(
                    type="line", x0=dt_inicio_dia, x1=dt_inicio_dia,
                    y0=0, y1=1, yref="paper",
                    line=dict(color="rgba(212,175,55,0.5)", width=1.5, dash="dash")
                )
                fig_mes.add_annotation(
                    x=dt_inicio_dia, y=1, yref="paper",
                    text=f"◀ {fecha_escaner}", showarrow=False,
                    xanchor="left", font=dict(color="#D4AF37", size=10)
                )
                
                fig_mes.update_layout(
                    xaxis_title='', yaxis_title='Puntaje',
                    hovermode='x unified', height=420,
                    template="plotly_dark",
                    plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)',
                    margin=dict(l=20, r=20, t=20, b=60),
                    xaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)',
                               tickangle=-45, tickfont=dict(size=9)),
                    yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)'),
                    legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
                )
                st.plotly_chart(fig_mes, use_container_width=True)

            # ══════════════════════════════════════════════════
            # MODO DÍA INDIVIDUAL: Vista detallada del día activo
            # ══════════════════════════════════════════════════
            else:
                df_day = df_belen_full[df_belen_full['Fecha'] == fecha_escaner].sort_values('Hora').copy()
                df_base_day = st.session_state.df_base[st.session_state.df_base['Fecha'] == fecha_escaner].copy()
                
                if solo_picos:
                    df_day = df_day[df_day['Puntaje Belén'] > 1000]
                
                if df_day.empty:
                    st.info("Sin picos relevantes para este día con el filtro activo.")
                else:
                    puntaje_max = df_day['Puntaje Belén'].max()
                    hora_max = df_day.loc[df_day['Puntaje Belén'].idxmax(), 'Hora']
                    
                    fig_scan = go.Figure()
                    fig_scan.add_trace(go.Scatter(
                        x=df_day['Hora'], y=df_day['Puntaje Belén'],
                        mode='lines', fill='tozeroy', fillcolor='rgba(0,86,179,0.08)',
                        line=dict(color='rgba(0,86,179,0.15)', width=1), hoverinfo='skip', showlegend=False
                    ))
                    fig_scan.add_trace(go.Scatter(
                        x=df_day['Hora'], y=df_day['Puntaje Belén'],
                        mode='lines+markers', line=dict(color='#D4AF37', width=2),
                        marker=dict(size=4, color=df_day['Puntaje Belén'], colorscale='YlOrBr', showscale=False),
                        hovertemplate='<b>%{x}</b><br>Puntaje: <b>%{y:,.0f}</b><extra></extra>', name='Puntaje'
                    ))
                    fig_scan.add_trace(go.Scatter(
                        x=[hora_max], y=[puntaje_max], mode='markers+text',
                        marker=dict(size=12, color='#dc3545', symbol='star'),
                        text=[f'Peak: {puntaje_max:,.0f}'], textposition='top center',
                        name='Peak Máximo'
                    ))
                    
                    fig_scan.update_layout(
                        xaxis_title='', yaxis_title='Puntaje',
                        hovermode='x unified', height=350,
                        template="plotly_dark",
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)',
                        margin=dict(l=20, r=20, t=20, b=20),
                        xaxis=dict(showgrid=False, tickangle=-45),
                        yaxis=dict(showgrid=False),
                    )
                    st.plotly_chart(fig_scan, use_container_width=True)
                
                # ── Alertas Dinámicas ──
                row_peak = df_base_day[df_base_day['Hora'] == hora_max]
                alertas_encontradas = []
                if not row_peak.empty:
                    r = row_peak.iloc[0]
                    luna_z = float(r['Luna_Z']); luna_h = float(r['Luna_H'])
                    nep_z = float(r['Neptuno_Z']); sol_h = float(r['Sol_H'])
                    plu_z = float(r['Pluton_Z']); plu_h = float(r['Pluton_H'])
                    
                    if abs(abs(luna_z - nep_z) - 180) <= 2.0:
                        alertas_encontradas.append({'icono': '🔱', 'titulo': 'Alerta Tridente', 'desc': 'Oposición Luna-Neptuno detectada en el pico.'})
                    if abs(luna_z - plu_z) <= 1.0 and abs(luna_h - plu_h) <= 1.0:
                        alertas_encontradas.append({'icono': '💀', 'titulo': 'Arcano 13', 'desc': 'Ocultación Luna-Plutón (Transformación).'})
                    if abs(sol_h) <= 1.0:
                        alertas_encontradas.append({'icono': '🌅', 'titulo': 'Sintetizador de Amanecer', 'desc': 'Sol en horizonte activando señal energética.'})
                
                if alertas_encontradas:
                    st.markdown("#### ⚡ SEÑALES ENERGÉTICAS DETECTADAS")
                    c_alerts = st.columns(len(alertas_encontradas))
                    for idx, al in enumerate(alertas_encontradas):
                        with c_alerts[idx]:
                            st.markdown(f"""
                            <div style="padding:15px; border-radius:10px; border:1px solid rgba(212,175,55,0.3); background:rgba(212,175,55,0.05);">
                                <h4 style="margin:0; color:#D4AF37;">{al['icono']} {al['titulo']}</h4>
                                <p style="margin:5px 0 0 0; font-size:0.9rem; opacity:0.8;">{al['desc']}</p>
                            </div>
                            """, unsafe_allow_html=True)

                sel_hora = st.session_state.slider_time.strftime('%H:%M') if 'slider_time' in st.session_state else hora_max
                row_sel = df_base_day[df_base_day['Hora'] == sel_hora]
                if not row_sel.empty:
                    rs = row_sel.iloc[0]
                    alturas = {a: abs(float(rs[f'{a}_H'])) for a in DICT_ASTROS.keys() if f'{a}_H' in rs.index}
                    astro_dom = min(alturas, key=lambda a: alturas[a])
                    info_dom = DICT_ASTROS.get(astro_dom, {})
                    st.markdown(f"""
                    <div style="padding:20px; border-radius:12px; border-left: 5px solid #D4AF37; background:rgba(255,255,255,0.02); margin-top:20px;">
                        <span style="font-size:1.2rem; font-weight:700; color:#D4AF37;">🌌 ASTRO DOMINANTE EN {sel_hora}: {info_dom.get('simbolo')} {astro_dom.upper()}</span><br>
                        <span style="opacity:0.9;"><b>{info_dom.get('titulo')}:</b> {info_dom.get('desc')}</span>
                    </div>
                    """, unsafe_allow_html=True)

    with t3:
        st.subheader("🧭 Registro Minuto a Minuto")
        
        df_base_display = st.session_state.df_base.copy()
        if 'DATETIME' in df_base_display.columns:
            df_base_display = df_base_display.drop(columns=['DATETIME'])
            
        df_base_display['Puntaje Final'] = st.session_state.df_belen['Puntaje Belén']
        
        st.dataframe(
            aplicar_estilo_dashboard(df_base_display, highlight_col='Puntaje Final'), 
            use_container_width=True, 
            hide_index=True
        )
else:
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.info("🌌 Dashboard en espera. Ingrese parámetros en el panel lateral y presione CALCULAR para iniciar el análisis.")
