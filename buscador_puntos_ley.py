import pandas as pd

# CONFIGURACIÓN DE REGLAS "LEY" (Basado en el sistema 360)
DIVISORES_CRITICOS = [360, 180, 90, 45, 33, 27, 22.5, 13.33, 9]
MARGEN_ERROR = 3.0  # El margen de resonancia que definimos

def es_punto_ley(valor):
    """Verifica si un grado está cerca de un divisor crítico."""
    if pd.isna(valor): return False, None
    valor_abs = abs(valor)
    for divisor in DIVISORES_CRITICOS:
        # Verifica si el valor está en el rango de +/- 3 grados del divisor
        if abs(valor_abs - divisor) <= MARGEN_ERROR or abs(valor_abs % divisor) <= MARGEN_ERROR:
            return True, divisor
    return False, None

def escanear_tabla_antigravity(df_resultados):
    """Analiza la tabla generada y detecta las resonancias."""
    alertas = []
    # Identifica automáticamente las columnas de los planetas
    astros_objetivo = [col for col in df_resultados.columns if col not in ['Fecha', 'Hora', 'index']]

    for index, fila in df_resultados.iterrows():
        coincidencias = 0
        detalles = []
        
        for astro in astros_objetivo:
            grado = fila[astro]
            es_ley, base = es_punto_ley(grado)
            
            if es_ley:
                coincidencias += 1
                detalles.append(f"{astro}: {grado}° (Ley {base})")
        
        # Solo registra si hay 3 o más astros en resonancia (punto ley)
        if coincidencias >= 3:
            nivel = "CRÍTICO (PENTAGRAMA)" if coincidencias >= 5 else "AVISO"
            alertas.append({
                "Fecha_Hora": fila.get('Fecha', index),
                "Nivel": nivel,
                "Total_Astros": coincidencias,
                "Resonancia": ", ".join(detalles)
            })

    return pd.DataFrame(alertas)

def analizar_momento_antigravity(row):
    """
    Analiza un único registro buscando resonancias, nivelaciones y ocultaciones.
    Retorna EXACTAMENTE 7 variables en orden:
    (nivel_str, astros_count, detalle_tecnico, es_critico, n_ley, n_vert, n_niv)
    """
    # 0 añadido como divisor válido (Horizonte 0°)
    DIVISORES = [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 33, 36, 40, 45, 60, 72, 80, 90, 120, 180, 360]
    ASTROS = ['Sol', 'Luna', 'Neptuno', 'Jupiter', 'Saturno', 'Venus', 'Urano', 'Marte', 'Mercurio', 'Pluton']
    
    puntos_ley_info = []
    
    # 1. Puntos Ley (Divisores absolutos) — margen estricto <= 2°
    puntos_ley_z = []
    puntos_ley_h = []
    for astro in ASTROS:
        z = abs(float(row.get(f'{astro}_Z', 0)))
        h = abs(float(row.get(f'{astro}_H', 0)))
        
        for d in DIVISORES:
            if abs(z - d) <= 2.0:
                puntos_ley_z.append((astro, "Acimut", d))
                break
        for d in DIVISORES:
            if abs(h - d) <= 2.0:
                puntos_ley_h.append((astro, "Altura", d))
                break

    puntos_ley_info = puntos_ley_z + puntos_ley_h
    astros_ley_unicos = set([x[0] for x in puntos_ley_info])
    num_ley = len(astros_ley_unicos)

    # 2. Alineación Vertical (Z) y Horizontal (H)
    alineaciones_v = []
    alineaciones_h = []
    for i in range(len(ASTROS)):
        grupo_v = [ASTROS[i]]
        grupo_h = [ASTROS[i]]
        z_base = float(row.get(f'{ASTROS[i]}_Z', 0))
        h_base = float(row.get(f'{ASTROS[i]}_H', 0))
        for j in range(len(ASTROS)):
            if i == j: continue
            if abs(z_base - float(row.get(f'{ASTROS[j]}_Z', 0))) <= 2.0:
                grupo_v.append(ASTROS[j])
            if abs(h_base - float(row.get(f'{ASTROS[j]}_H', 0))) <= 2.0:
                grupo_h.append(ASTROS[j])
        
        if len(grupo_v) >= 4:
            alineaciones_v.append(set(grupo_v))
        if len(grupo_h) >= 4:
            alineaciones_h.append(set(grupo_h))

    num_verticales = max([len(g) for g in alineaciones_v]) if alineaciones_v else 0
    num_nivelados = max([len(g) for g in alineaciones_h]) if alineaciones_h else 0
    
    # 3. Determinación de Niveles de Alerta
    nivel_str = ""
    es_critico = False
    
    if num_ley >= 6: # EXTREMO (6 a 10 astros)
        nivel_str = "EXTREMO"
        es_critico = True
    elif num_ley >= 5: # PELIGRO (5 astros)
        nivel_str = "PELIGRO"
    elif num_ley >= 3: # AVISO (3 o 4 astros)
        nivel_str = "AVISO"

    detalle_parts = []
    
    # 4. Gatillo Lunar
    gatillos = []
    if nivel_str in ["PELIGRO", "EXTREMO"]:
        luna_z = float(row.get('Luna_Z', 0))
        luna_h = float(row.get('Luna_H', 0))
        
        if abs(luna_h - 0.0) <= 1.0:
            gatillos.append("Gatillo Lunar Activado (Luna en Altura 0°)")
            
        for astro in ASTROS:
            if astro == 'Luna': continue
            az = float(row.get(f'{astro}_Z', 0))
            ah = float(row.get(f'{astro}_H', 0))
            if abs(luna_z - az) <= 1.0 and abs(luna_h - ah) <= 1.0:
                gatillos.append(f"Gatillo Lunar Activado (Conjunción Luna-{astro})")
    
    # 5. Formateo del Detalle
    if num_ley > 0:
        res_strings = [f"{astro} {eje} ({d}°)" for astro, eje, d in puntos_ley_info]
        detalle_parts.append("Puntos Ley: " + ", ".join(res_strings))
        
    if num_verticales >= 4:
        detalle_parts.append(f"Alineación Vertical ({num_verticales} astros)")
    if num_nivelados >= 4:
        detalle_parts.append(f"Nivelación Horizontal ({num_nivelados} astros)")

    if gatillos:
        detalle_parts.extend(list(set(gatillos)))
        
    detalle = " | ".join(detalle_parts)
    astros_count = max(num_ley, num_nivelados, num_verticales)

    return nivel_str, astros_count, detalle, es_critico, num_ley, num_verticales, num_nivelados