import requests
import csv
import os
import statistics
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN GLOBAL =================
ARCHIVO_CSV = "datos_ocupacion_ingresos.csv"

# FECHA: Analizamos MAÑANA (days=1) o HOY (days=0)
FECHA_OBJETIVO = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')

URL_API = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- CONFIGURACIÓN DE PRECIOS POR DEFECTO (PLAN B) ---
# Si a una hora nadie ha dejado pista libre, no sabemos el precio exacto.
# Usamos estos valores estimados (Euros por minuto).
PRECIO_VALLE_ESTIMADO = 0.20 # ~12€/hora (Mañanas)
PRECIO_PICO_ESTIMADO = 0.40  # ~24€/hora (Tardes)
HORA_INICIO_PICO = "17:00"

# ================= BASE DE DATOS DE CLUBES =================
CLUBES = [
    {
        "nombre_club": "Padel Solana",
        "tenant_id": "0a0c8c8c-5246-40b3-a50f-180635ca4554",
        "mapeo": {
            "62816a8e-5167-44f2-99cb-4dd1695fd406": "Pista 4",
            "2371be7f-8358-4bb6-8535-4134a6ce2d67": "Pista 8",
            "0b492175-e1d7-481a-88dc-cc3ecbf7a900": "Pista 11", 
            "d1cd9454-0293-4ba6-b679-62e72f100f43": "Pista 5",
            "356e2dec-0b6b-4ff5-83da-5f63756ac87d": "Pista 7",
            "74e3ef75-ec94-4ef9-954f-88b561d18a01": "Pista 1",
            "11ecb5ad-6aa1-4aba-a19a-5879aacb172c": "Pista 9",
            "3d7b2198-b947-4706-8d97-6879a962614e": "Pista 2",
            "e7511a56-7711-4477-b8f8-0a9b8d2636e9": "Pista 10",
            "80dddb6b-bc11-44ba-8531-7fd9bad76dd7": "Pista 6",
            "3632ae0d-e42b-4ca0-8784-2e25518990e7": "Pista 3"
        }
    },
    {
        "nombre_club": "Padel Network",
        "tenant_id": "da7ab727-43b3-11e8-8674-52540049669c",
        "mapeo": {
            "2a669603-4b91-4e80-b108-5a916132d05b": "Pista 1",
            "45081fda-e176-4fc7-b3ab-9a238cca3b9c": "Pista 3",
            "56513089-7634-4569-9853-91962a4436e3": "Pista 5",
            "1c56ea5d-2b39-4b6b-ad7c-f793361d8b69": "Pista 6",
            "44fcabee-4028-40ea-8f42-e8016292acf6": "Pista 4",
            "b39d6a3d-f26b-4904-bee4-ae5040d7f832": "Pista 2",
            "603f39ff-aed9-41e5-bb57-3217e180326e": "Pista 7"
        }
    },
    {
        "nombre_club": "Padel RR",
        "tenant_id": "d215ce61-7526-48e7-bfa1-d6ca3b58f7ab",
        "mapeo": {
            "ed32ed5b-435e-43f8-a51b-20126c9b55b3": "Pista 2",
            "dcbdef4e-fe3c-411c-bb04-cc75394b4897": "Pista 4",
            "c0407ab1-0a86-4098-b1e0-fe96be920db5": "Pista 5",
            "fb5a39e8-8b51-42eb-9190-1ba236ad9d6a": "Pista 6",
            "d3a35113-65cf-4e23-a732-7d5df7902162": "Pista 1",
            "6a487789-9041-465c-9462-da0a77cea284": "Pista 3"
        }
    },
    {
        "nombre_club": "Padel Planet",
        "tenant_id": "da7b9285-43b3-11e8-8674-52540049669c",
        "mapeo": {
            "2ffaa3ad-de0a-4741-a52d-004babe33bf5": "Pista 2",
            "eb7e491c-946f-4877-b185-a78d7a387312": "Pista 6",
            "ce6b2413-e3d8-4d0b-a3b9-df5e627f7ddc": "Pista 3",
            "41a4fc33-89f7-470c-b912-3b29e0e8940c": "Pista 5",
            "b0ad919e-384b-42b5-99c3-47944dd36284": "Pista 4",
            "91be3fbd-893b-499f-8dbd-c8d7333cf4cc": "Pista 1"
        }
    },
    {
        "nombre_club": "Padel Attraction",
        "tenant_id": "8424b0c5-64c6-4516-8ee5-e4ef62c2fb67",
        "mapeo": {
            "11c655ab-773b-4bec-b754-b87faeb0f242": "Pista 3",
            "443fbc1a-a1f0-41e7-abf7-f61a236e9cf6": "Pista 4",
            "00c2c25f-4d2a-45b4-82ee-75b28df75aaa": "Pista 2",
            "d6a75ea1-7329-4d62-9fe3-eae1da8d9464": "Pista 1"
        }
    },
    {
        "nombre_club": "Padel Soto",
        "tenant_id": "bfe49a05-eed7-4948-b83f-b94b8e70ee16",
        "mapeo": {
            "d3be1291-c384-46a0-8eb3-637e3569047c": "Pista 2",
            "a2718e76-f428-4ac2-a76e-111633ed04a9": "Pista 14",
            "0f737f3c-a58f-4260-8e01-4ffd0b653e13": "Pista 11",
            "5e646e78-440a-420c-ba92-324e7161403a": "Pista 5",
            "73a4fac5-3f5d-4f9e-9ab6-95f4dc9115b7": "Pista 7",
            "55a78a8d-5976-4a74-b14b-ff63dfe481a6": "Pista 9",
            "cba19195-cebb-4d2c-9107-678e16e48088": "Pista 4",
            "e2139d12-054f-461e-8b74-765c55389977": "Pista 10",
            "cd1e4f0e-246b-4213-95b7-ede021d80186": "Pista 1",
            "906fa015-89f5-4a98-b95b-7b77587b6d9a": "Pista 8",
            "f3cdc820-c3fd-49d0-a97e-4f456c928178": "Pista 13",
            "060b1b54-2fa5-487d-a939-a644009cb732": "Pista 3",
            "2913fc27-7af0-4f2b-90fa-862bca775b21": "Pista 6",
            "21d5c399-6619-4807-ac57-c980f3dcfde6": "Pista 12"
        }
    }
]

# ================= FUNCIONES DE HORARIO =================

def obtener_horario_club(nombre_club, fecha_str):
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday()
    es_finde = dia_semana >= 5

    if nombre_club == "Padel Solana": return ("09:00", "22:00") if es_finde else ("09:00", "23:00")
    elif nombre_club == "Padel Network": return ("09:00", "22:00") if es_finde else ("10:00", "23:30")
    elif nombre_club == "Padel RR":
        if es_finde: return "09:00", "22:30"
        elif dia_semana == 0: return "10:00", "23:30"
        else: return "08:00", "23:30"
    elif nombre_club == "Padel Planet": return ("09:00", "22:30") if es_finde else ("09:00", "23:59")
    elif nombre_club == "Padel Attraction": return ("09:00", "22:00") if es_finde else ("09:00", "23:30")
    elif nombre_club == "Padel Soto": return ("09:00", "22:30") if es_finde else ("09:00", "23:30")
    
    return "09:00", "22:00"

def es_hora_pasada(fecha_str, hora_str):
    try:
        fecha_hora_obj = datetime.strptime(f"{fecha_str} {hora_str}", "%Y-%m-%d %H:%M")
        return fecha_hora_obj < datetime.now()
    except: return False

def agrupar_horas_consecutivas(horas):
    if not horas: return []
    horas_ordenadas = sorted(horas)
    intervalos = []
    
    inicio = horas_ordenadas[0]
    fin = horas_ordenadas[0]
    
    for i in range(1, len(horas_ordenadas)):
        hora_actual = datetime.strptime(horas_ordenadas[i], "%H:%M")
        hora_anterior = datetime.strptime(horas_ordenadas[i-1], "%H:%M")
        
        if (hora_actual - hora_anterior).total_seconds() == 1800: # 30 min
            fin = horas_ordenadas[i]
        else:
            fin_dt = datetime.strptime(fin, "%H:%M") + timedelta(minutes=30)
            intervalos.append((inicio, fin_dt.strftime("%H:%M")))
            inicio = horas_ordenadas[i]
            fin = horas_ordenadas[i]
            
    fin_dt = datetime.strptime(fin, "%H:%M") + timedelta(minutes=30)
    intervalos.append((inicio, fin_dt.strftime("%H:%M")))
    return intervalos

# ================= FUNCIONES FINANCIERAS (NUEVAS) =================

def construir_mapa_precios(items_api):
    """
    Analiza las pistas libres para saber a cuánto se está vendiendo el minuto.
    Retorna: {'18:00': 0.40, '19:00': 0.45, ...}
    """
    precios_por_hora = {} 

    for pista in items_api:
        for slot in pista.get('slots', []):
            try:
                # 1. Sacar precio limpio
                price_data = slot.get('price')
                raw_price = 0.0
                if isinstance(price_data, str): 
                    raw_price = float(price_data.split()[0])
                elif isinstance(price_data, dict):
                    raw_price = float(price_data.get('amount', 0))
                    if raw_price > 200: raw_price /= 100 # Céntimos
                elif isinstance(price_data, (int, float)):
                    raw_price = float(price_data)

                # 2. Sacar duración
                duration = slot.get('duration', 60)
                
                # 3. Calcular Precio por Minuto (PPM)
                if duration > 0 and raw_price > 0:
                    ppm = raw_price / duration
                    
                    # 4. Ajustar hora (+1h) y guardar en mapa
                    raw_time = slot.get('start_time')[:5]
                    dt_local = datetime.strptime(raw_time, "%H:%M") + timedelta(hours=1)
                    hora_local = dt_local.strftime("%H:%M")
                    
                    if hora_local not in precios_por_hora:
                        precios_por_hora[hora_local] = []
                    precios_por_hora[hora_local].append(ppm)
            except: continue
            
    # Hacer media de precios si hay varios
    mapa_final = {}
    for h, lista in precios_por_hora.items():
        if lista:
            mapa_final[h] = statistics.mean(lista)
            
    return mapa_final

def obtener_precio_referencia(hora_inicio_str, mapa_precios):
    """Busca el precio real o usa la estimación por defecto."""
    if hora_inicio_str in mapa_precios:
        return mapa_precios[hora_inicio_str]
    
    # Si no hay datos reales, usamos Plan B
    if hora_inicio_str >= HORA_INICIO_PICO:
        return PRECIO_PICO_ESTIMADO
    else:
        return PRECIO_VALLE_ESTIMADO

# ================= FUNCIONES PRINCIPALES =================

def guardar_datos_actualizados(nuevos_datos):
    datos_existentes = {}
    if os.path.isfile(ARCHIVO_CSV):
        try:
            with open(ARCHIVO_CSV, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Clave única para evitar duplicados
                    clave = (row['fecha_reserva'], row['club'], row['pista'], row['hora_inicio'])
                    datos_existentes[clave] = row
        except: pass
    
    # Actualizar/Sobrescribir con nuevos datos
    for dato in nuevos_datos:
        clave = (dato['fecha_reserva'], dato['club'], dato['pista'], dato['hora_inicio'])
        datos_existentes[clave] = dato
    
    todos_datos = list(datos_existentes.values())
    todos_datos.sort(key=lambda x: (x['fecha_reserva'], x['club'], x['pista'], x['hora_inicio']))
    
    with open(ARCHIVO_CSV, mode='w', newline='', encoding='utf-8') as f:
        # AÑADIMOS NUEVAS COLUMNAS AL CSV
        columnas = ['fecha_captura', 'fecha_reserva', 'club', 'pista', 'hora_inicio', 'hora_fin', 'estado', 'duracion_min', 'ingreso_estimado']
        writer = csv.DictWriter(f, fieldnames=columnas)
        writer.writeheader()
        writer.writerows(todos_datos)
    
    print(f"   💾 Base de datos actualizada con {len(nuevos_datos)} registros nuevos.")

def procesar_club(club):
    print(f"\n📡 Analizando: {club['nombre_club']}...")
    apertura, cierre = obtener_horario_club(club['nombre_club'], FECHA_OBJETIVO)
    
    # Filtros de fecha
    ahora = datetime.now()
    fecha_hoy = ahora.strftime('%Y-%m-%d')
    hora_actual_str = ahora.strftime('%H:%M')
    es_hoy = (FECHA_OBJETIVO == fecha_hoy)

    if es_hoy: print(f"   ⚠️ MODO HOY: Filtrando horas pasadas (< {hora_actual_str})")

    try:
        resp = requests.get(URL_API, headers=HEADERS, params={
            "tenant_id": club['tenant_id'], "date": FECHA_OBJETIVO, "sport_id": "PADEL"
        })
        data = resp.json()
        items = data if isinstance(data, list) else data.get('data', [])
    except: return []

    # --- 1. CONSTRUIR MAPA DE PRECIOS (Finanzas) ---
    mapa_precios_hoy = construir_mapa_precios(items)
    # -----------------------------------------------

    registros_club = []
    fecha_captura = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for pista in items:
        rid = pista.get('resource_id')
        nombre_pista = club['mapeo'].get(rid, f"ID {rid}")
        
        # A. Generar Parrilla Teórica
        horas_ocupadas = []
        act = datetime.strptime(apertura, "%H:%M")
        if cierre == "23:59": fin = act.replace(hour=23, minute=59)
        else: fin = datetime.strptime(cierre, "%H:%M")

        while act < fin:
            h_str = act.strftime("%H:%M")
            if es_hoy and h_str < hora_actual_str: # Filtro pasado
                pass
            else:
                horas_ocupadas.append(h_str)
            act += timedelta(minutes=30)
            
        # B. Restar Libres
        for slot in pista.get('slots', []):
            try:
                raw = slot.get('start_time')
                dur = slot.get('duration', 60)
                dt_local = datetime.strptime(raw[:5], "%H:%M") + timedelta(hours=1)
                
                bloques = int(dur / 30)
                for i in range(bloques):
                    t_str = (dt_local + timedelta(minutes=30*i)).strftime("%H:%M")
                    if t_str in horas_ocupadas:
                        horas_ocupadas.remove(t_str)
            except: continue

        # C. Agrupar y Calcular Precios
        horas_ocupadas_final = []
        for h in horas_ocupadas:
            # Doble chequeo por si acaso
            if es_hoy and es_hora_pasada(FECHA_OBJETIVO, h): continue
            horas_ocupadas_final.append(h)
        
        intervalos = agrupar_horas_consecutivas(horas_ocupadas_final)
        
        for inicio, fin in intervalos:
            # Calcular duración del bloqueo
            dt_ini = datetime.strptime(inicio, "%H:%M")
            dt_fin = datetime.strptime(fin, "%H:%M")
            duracion_min = int((dt_fin - dt_ini).total_seconds() / 60)
            
            # --- CÁLCULO FINANCIERO ---
            ppm = obtener_precio_referencia(inicio, mapa_precios_hoy)
            ingreso_estimado = round(duracion_min * ppm, 2)
            # --------------------------

            registros_club.append({
                'fecha_captura': fecha_captura,
                'fecha_reserva': FECHA_OBJETIVO,
                'club': club['nombre_club'],
                'pista': nombre_pista,
                'hora_inicio': inicio,
                'hora_fin': fin,
                'estado': 'OCUPADO',
                'duracion_min': duracion_min,
                'ingreso_estimado': ingreso_estimado
            })
            
    return registros_club

# ================= EJECUCIÓN =================
if __name__ == "__main__":
    print(f"--- INICIANDO ESCANEO FINANCIERO ({FECHA_OBJETIVO}) ---")
    
    todos_datos = []
    for c in CLUBES:
        todos_datos.extend(procesar_club(c))
    
    if todos_datos:
        guardar_datos_actualizados(todos_datos)
    else:
        print("\n🟢 Todo libre. Nada que guardar.")
    print("\n✅ Proceso finalizado.")