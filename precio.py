import requests
import csv
import time
import os
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
ARCHIVO_SALIDA = "precios_semanales_padel.csv"
DIAS_A_ANALIZAR = 7  # Próxima semana completa

URL_API = "https://playtomic.com/api/clubs/availability"

HEADERS_HTTP = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json"
}

CLUBES = [
    {"nombre": "Padel Solana", "tenant_id": "0a0c8c8c-5246-40b3-a50f-180635ca4554"},
    {"nombre": "Padel Network", "tenant_id": "da7ab727-43b3-11e8-8674-52540049669c"},
    {"nombre": "Padel RR", "tenant_id": "d215ce61-7526-48e7-bfa1-d6ca3b58f7ab"},
    {"nombre": "Padel Planet", "tenant_id": "da7b9285-43b3-11e8-8674-52540049669c"},
    {"nombre": "Padel Attraction", "tenant_id": "8424b0c5-64c6-4516-8ee5-e4ef62c2fb67"},
    {"nombre": "Padel Soto", "tenant_id": "bfe49a05-eed7-4948-b83f-b94b8e70ee16"}
]

DIAS_SEMANA_ES = {
    0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 
    4: "Viernes", 5: "Sábado", 6: "Domingo"
}

# ================= FUNCIONES AUXILIARES =================

def limpiar_precio(precio_raw):
    try:
        if not precio_raw: return None
        valor = 0.0
        if isinstance(precio_raw, (int, float)):
            valor = float(precio_raw)
        elif isinstance(precio_raw, str):
            valor = float(precio_raw.split()[0])
        elif isinstance(precio_raw, dict):
            valor = float(precio_raw.get('amount', 0))
            if valor > 200: valor /= 100
        return round(valor, 2)
    except Exception:
        return None

def obtener_datos_api(tenant_id, fecha):
    params = {"tenant_id": tenant_id, "date": fecha, "sport_id": "PADEL"}
    try:
        resp = requests.get(URL_API, headers=HEADERS_HTTP, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return data if isinstance(data, list) else data.get('data', [])
    except Exception as e:
        print(f"   ❌ Error API: {e}")
        return []

# ================= GESTIÓN DE ARCHIVOS (NO REPETIDOS) =================

def guardar_actualizacion(nuevos_datos, fechas_afectadas):
    """
    Lee el CSV, elimina los registros antiguos de las 'fechas_afectadas'
    y escribe los 'nuevos_datos'. Mantiene el histórico de otros días.
    """
    columnas = [
        "Fecha_Consulta", "Nombre_Club", "Fecha_Reserva", 
        "Dia_Semana", "Hora", "Duracion_Min", 
        "Precio_EUR", "Tipo_Pista_ID"
    ]
    datos_finales = []

    # 1. Leer datos existentes (Histórico)
    if os.path.isfile(ARCHIVO_SALIDA):
        try:
            with open(ARCHIVO_SALIDA, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # SI la fecha de esa fila NO está en las que acabamos de escanear, la guardamos.
                    # (Es decir, mantenemos el pasado o fechas no tocadas hoy)
                    if row['Fecha_Reserva'] not in fechas_afectadas:
                        datos_finales.append(row)
        except Exception as e:
            print(f"⚠️ Aviso: No se pudo leer el archivo anterior ({e}). Se creará uno nuevo.")

    # 2. Añadir los datos nuevos
    datos_finales.extend(nuevos_datos)

    # 3. Escribir todo de nuevo
    try:
        with open(ARCHIVO_SALIDA, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=columnas)
            writer.writeheader()
            writer.writerows(datos_finales)
        print(f"💾 Guardado exitoso: {len(datos_finales)} registros en total.")
    except Exception as e:
        print(f"❌ Error crítico guardando el archivo: {e}")

# ================= LÓGICA PRINCIPAL =================

def ejecutar_auditoria():
    print(f"🚀 INICIANDO AUDITORÍA DE PRECIOS ({DIAS_A_ANALIZAR} DÍAS)")
    print("-" * 60)

    fecha_consulta = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    todos_los_registros = []
    fechas_analizadas = [] # Lista para saber qué borrar del CSV viejo

    # 1. Bucle por DÍAS
    for i in range(1, DIAS_A_ANALIZAR + 1):
        fecha_obj = datetime.now() + timedelta(days=i)
        fecha_str = fecha_obj.strftime("%Y-%m-%d")
        dia_nombre = DIAS_SEMANA_ES[fecha_obj.weekday()]
        
        fechas_analizadas.append(fecha_str) # Registramos la fecha
        print(f"\n📅 Analizando fecha: {fecha_str} ({dia_nombre})")

        # 2. Bucle por CLUBES
        for club in CLUBES:
            print(f"   > {club['nombre']}...", end=" ")
            items = obtener_datos_api(club['tenant_id'], fecha_str)
            count = 0

            for recurso in items:
                rid = recurso.get('resource_id', 'N/A')
                for slot in recurso.get('slots', []):
                    # Extracción
                    raw_start = slot.get('start_time')
                    raw_price = slot.get('price')
                    duration = slot.get('duration')

                    if not raw_start or raw_price is None or not duration: continue
                    precio = limpiar_precio(raw_price)
                    if precio is None: continue

                    # Ajuste Hora (+1h Invierno)
                    try:
                        h_utc = datetime.strptime(raw_start[:5], "%H:%M")
                        h_local = (h_utc + timedelta(hours=1)).strftime("%H:%M")
                    except: h_local = raw_start[:5]

                    todos_los_registros.append({
                        "Fecha_Consulta": fecha_consulta,
                        "Nombre_Club": club['nombre'],
                        "Fecha_Reserva": fecha_str,
                        "Dia_Semana": dia_nombre,
                        "Hora": h_local,
                        "Duracion_Min": duration,
                        "Precio_EUR": precio,
                        "Tipo_Pista_ID": rid
                    })
                    count += 1
            print(f"✅ {count} tarifas.")
            time.sleep(0.1)

    print("-" * 60)
    
    # 3. GUARDADO INTELIGENTE
    if todos_los_registros:
        print(f"🔄 Actualizando base de datos para las fechas: {fechas_analizadas[0]} a {fechas_analizadas[-1]}...")
        guardar_actualizacion(todos_los_registros, fechas_analizadas)
    else:
        print("⚠️ No se encontraron datos nuevos. No se ha modificado el archivo.")

    print(f"🎉 PROCESO FINALIZADO.")

if __name__ == "__main__":
    ejecutar_auditoria()