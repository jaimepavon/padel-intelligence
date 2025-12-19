import requests
import sqlite3
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "0a0c8c8c-5246-40b3-a50f-180635ca4554" 
FECHA_OBJETIVO = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
DB_NAME = "padel_data.db"

# Endpoints
URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"

# Configuración de bloques de 30 minutos
CONFIG = {
    "HORA_APERTURA": "08:00",
    "HORA_CIERRE": "23:00",
    "DURACION_BLOQUE": 30  # minutos
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Referer": "https://playtomic.com/",
}

# ================= BASE DE DATOS =================
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS bloques_ocupados")
        cur.execute("""
            CREATE TABLE bloques_ocupados (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                club_id TEXT,
                fecha TEXT,
                resource_id TEXT, 
                pista_nombre TEXT,
                bloque_hora TEXT,
                duracion_min INTEGER DEFAULT 30,
                captured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(fecha, resource_id, bloque_hora)
            )
        """)
        
        # Tabla para debugging
        cur.execute("DROP TABLE IF EXISTS debug_slots")
        cur.execute("""
            CREATE TABLE debug_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource_id TEXT,
                pista_nombre TEXT,
                start_time TEXT,
                duration INTEGER,
                bloques_libres TEXT,
                captured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    print("📁 Base de datos lista y limpia.")

def save_bloque_ocupado(club_id, fecha, resource_id, nombre_pista, bloque_hora):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        query = """
            INSERT INTO bloques_ocupados (club_id, fecha, resource_id, pista_nombre, bloque_hora)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(fecha, resource_id, bloque_hora) 
            DO UPDATE SET captured_at=CURRENT_TIMESTAMP
        """
        cur.execute(query, (club_id, fecha, resource_id, nombre_pista, bloque_hora))
        conn.commit()

def save_debug_slot(resource_id, pista_nombre, start_time, duration, bloques_libres):
    with sqlite3.connect(DB_NAME) as conn:
        cur = conn.cursor()
        query = """
            INSERT INTO debug_slots (resource_id, pista_nombre, start_time, duration, bloques_libres)
            VALUES (?, ?, ?, ?, ?)
        """
        cur.execute(query, (resource_id, pista_nombre, start_time, duration, json.dumps(bloques_libres)))
        conn.commit()

# ================= LÓGICA DE BLOQUES DE 30 MINUTOS =================
def generar_todos_los_bloques():
    """Genera todos los bloques de 30 minutos desde 08:00 hasta 22:30"""
    bloques = []
    hora_actual = datetime.strptime(CONFIG["HORA_APERTURA"], "%H:%M")
    hora_cierre = datetime.strptime(CONFIG["HORA_CIERRE"], "%H:%M")
    
    while hora_actual < hora_cierre:
        bloques.append(hora_actual.strftime("%H:%M"))
        hora_actual += timedelta(minutes=CONFIG["DURACION_BLOQUE"])
    
    print(f"   ⏰ Generados {len(bloques)} bloques teóricos: {bloques[:5]}...{bloques[-5:]}")
    return bloques

def calcular_bloques_libres(start_time, duration):
    """Calcula qué bloques de 30 minutos se liberan para un slot disponible"""
    bloques_libres = []
    
    try:
        # Convertir start_time a objeto datetime (manejar formato HH:MM:SS)
        if len(start_time) == 8:  # Formato HH:MM:SS
            inicio = datetime.strptime(start_time, "%H:%M:%S")
        else:  # Formato HH:MM
            inicio = datetime.strptime(start_time + ":00", "%H:%M:%S")
        
        # Calcular cuántos bloques de 30 minutos cubre la duración
        num_bloques = duration // CONFIG["DURACION_BLOQUE"]
        if duration % CONFIG["DURACION_BLOQUE"] != 0:
            num_bloques += 1  # Redondear hacia arriba si no es múltiplo exacto
        
        # Generar los bloques libres
        for i in range(num_bloques):
            bloque_hora = (inicio + timedelta(minutes=i * CONFIG["DURACION_BLOQUE"])).strftime("%H:%M")
            # Verificar que el bloque no pase del cierre
            if bloque_hora < CONFIG["HORA_CIERRE"]:
                bloques_libres.append(bloque_hora)
        
    except Exception as e:
        print(f"      ⚠️ Error procesando slot {start_time}: {e}")
    
    return bloques_libres

def procesar_disponibilidad_pista(resource_id, nombre_pista, slots_disponibles):
    """Procesa la disponibilidad de una pista y devuelve los bloques OCUPADOS"""
    
    print(f"      📊 Procesando {len(slots_disponibles)} slots disponibles...")
    
    # PASO 1: Inicializar todos los bloques como OCUPADOS (True)
    todos_los_bloques = generar_todos_los_bloques()
    estado_bloques = {bloque: True for bloque in todos_los_bloques}
    
    # Contador para debugging
    total_bloques_liberados = 0
    
    # PASO 2: Procesar slots disponibles (marcar como LIBRES = False)
    for slot in slots_disponibles:
        start_time = slot.get('start_time', '')
        duration = slot.get('duration', 0)
        
        if not start_time or duration == 0:
            continue
            
        # Calcular qué bloques se liberan
        bloques_libres = calcular_bloques_libres(start_time, duration)
        
        # Guardar información de debugging
        save_debug_slot(resource_id, nombre_pista, start_time, duration, bloques_libres)
        
        # Marcar estos bloques como LIBRES (False)
        bloques_liberados_en_slot = 0
        for bloque in bloques_libres:
            if bloque in estado_bloques and estado_bloques[bloque]:
                estado_bloques[bloque] = False
                bloques_liberados_en_slot += 1
        
        total_bloques_liberados += bloques_liberados_en_slot
        if bloques_liberados_en_slot > 0:
            print(f"         🟢 Slot {start_time} ({duration}min) -> Libera {bloques_liberados_en_slot} bloques: {bloques_libres}")
    
    # PASO 3: Filtrar solo los bloques que quedaron OCUPADOS (True)
    bloques_ocupados = [bloque for bloque, ocupado in estado_bloques.items() if ocupado]
    
    print(f"      📈 Resumen {nombre_pista}: {total_bloques_liberados} bloques liberados, {len(bloques_ocupados)} bloques ocupados")
    
    return bloques_ocupados

# ================= FUNCIONES AUXILIARES =================
def get_availability_data():
    params = { "tenant_id": TENANT_ID, "date": FECHA_OBJETIVO, "sport_id": "PADEL" }
    print(f"📡 Consultando disponibilidad para {FECHA_OBJETIVO}...")
    try:
        resp = requests.get(URL_AVAILABILITY, headers=HEADERS, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        print(f"   ✅ Datos recibidos: {len(data)} recursos")
        return data
    except Exception as e:
        print(f"❌ Error API: {e}")
        return None

def process_and_save(data):
    if not data: 
        return
    
    items = data if isinstance(data, list) else data.get('data', [])
    print(f"🔄 Procesando {len(items)} pistas con lógica de bloques de 30 minutos...")
    
    total_bloques_ocupados = 0
    
    for resource in items:
        r_id = resource.get('resource_id')
        if not r_id: 
            continue

        # Usar el ID como nombre temporal
        r_name = f"Pista {r_id[:8]}"
        slots_disponibles = resource.get('slots', [])
        
        print(f"   🎾 Procesando {r_name}: {len(slots_disponibles)} slots disponibles")
        
        # Procesar y obtener bloques ocupados
        bloques_ocupados = procesar_disponibilidad_pista(r_id, r_name, slots_disponibles)
        
        # Guardar cada bloque ocupado en la base de datos
        for bloque_hora in bloques_ocupados:
            save_bloque_ocupado(
                club_id=TENANT_ID,
                fecha=FECHA_OBJETIVO,
                resource_id=r_id,
                nombre_pista=r_name,
                bloque_hora=bloque_hora
            )
        
        total_bloques_ocupados += len(bloques_ocupados)
        print(f"      ✅ {len(bloques_ocupados)} bloques ocupados guardados")

    print(f"✅ FINALIZADO. Total de {total_bloques_ocupados} bloques OCUPADOS guardados.")

def verificar_resultados_detallado():
    print("\n--- 🕵️ VERIFICACIÓN DETALLADA ---")
    conn = sqlite3.connect(DB_NAME)
    
    # Mostrar por pista
    rows = conn.execute("""
        SELECT pista_nombre, COUNT(*) as total_bloques 
        FROM bloques_ocupados 
        GROUP BY pista_nombre
        ORDER BY total_bloques DESC
    """).fetchall()
    
    print("Resumen por pista:")
    total_general = 0
    for r in rows:
        print(f"   🎾 {r[0]}: {r[1]} bloques ocupados")
        total_general += r[1]
    
    print(f"\n📊 TOTAL GENERAL: {total_general} bloques ocupados")
    
    # Verificar datos de debug
    debug_rows = conn.execute("""
        SELECT pista_nombre, start_time, duration, bloques_libres 
        FROM debug_slots 
        WHERE pista_nombre LIKE '%Pista 62816%'
        LIMIT 5
    """).fetchall()
    
    if debug_rows:
        print(f"\n🔍 DEBUG - Primeros 5 slots de ejemplo (Pista 62816):")
        for r in debug_rows:
            print(f"   Slot: {r[1]} ({r[2]}min) -> Bloques libres: {r[3]}")
    
    # Mostrar distribución horaria
    dist_horaria = conn.execute("""
        SELECT bloque_hora, COUNT(*) as cantidad
        FROM bloques_ocupados
        GROUP BY bloque_hora
        ORDER BY bloque_hora
    """).fetchall()
    
    print(f"\n📅 DISTRIBUCIÓN POR HORAS:")
    for hora, cantidad in dist_horaria:
        print(f"   {hora}: {cantidad} pistas ocupadas")
    
    conn.close()

# ================= EJECUCIÓN PRINCIPAL =================
if __name__ == "__main__":
    init_db()
    
    # Obtenemos disponibilidad y procesamos
    datos = get_availability_data()
    process_and_save(datos)
    
    verificar_resultados_detallado()