import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "8424b0c5-64c6-4516-8ee5-e4ef62c2fb67" # Club Padel Hangar

# FECHA: "days=0" analiza HOY. Cambia a "days=1" para MAÑANA.
#FECHA = (datetime.now() + timedelta(days=0)).strftime('%Y-%m-%d')
FECHA = "2025-11-27"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- MAPEO DE PISTAS ---
MAPEO_PISTAS = {
    "11c655ab-773b-4bec-b754-b87faeb0f242": "Pista 3",
    "443fbc1a-a1f0-41e7-abf7-f61a236e9cf6": "Pista 4",
    "00c2c25f-4d2a-45b4-82ee-75b28df75aaa": "Pista 2",
    "d6a75ea1-7329-4d62-9fe3-eae1da8d9464": "Pista 1"
}

# --- HORARIO ---
def obtener_horario_exacto(fecha_str):
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday()
    if dia_semana <= 4: # Lunes a Viernes
        return "09:00", "23:30"
    else: # Sábado y Domingo
        return "09:00", "22:00"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Obtener horario de apertura/cierre
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    # 2. Datos de tiempo actual para el filtro inteligente
    ahora = datetime.now()
    fecha_hoy = ahora.strftime('%Y-%m-%d')
    hora_actual_str = ahora.strftime('%H:%M')
    es_hoy = (FECHA == fecha_hoy)

    print(f"📡 Analizando Club para el {FECHA}...")
    if es_hoy:
        print(f"⚠️ MODO HOY: Ignorando huecos anteriores a las {hora_actual_str}")
    
    try:
        # 3. Llamada a la API
        resp = requests.get(URL_AVAILABILITY, headers=HEADERS, params={
            "tenant_id": TENANT_ID, "date": FECHA, "sport_id": "PADEL"
        })
        data = resp.json()
        lista_pistas = data if isinstance(data, list) else data.get('data', [])

        resultados = []

        for pista in lista_pistas:
            rid = pista.get('resource_id')
            nombre = MAPEO_PISTAS.get(rid, f"ID {rid}") 

            # --- A. GENERAR PARRILLA DE 30 MINUTOS ---
            horas_ocupadas = []
            actual = datetime.strptime(APERTURA, "%H:%M")
            fin = datetime.strptime(CIERRE, "%H:%M")
            
            while actual < fin:
                str_hora = actual.strftime("%H:%M")
                
                # FILTRO DE TIEMPO REAL:
                # Si es hoy y la hora ya pasó, no la añadimos al análisis
                if es_hoy and str_hora < hora_actual_str:
                    actual += timedelta(minutes=30)
                    continue 
                
                horas_ocupadas.append(str_hora)
                actual += timedelta(minutes=30)
            
            total_slots_validos = len(horas_ocupadas)

            # --- B. RESTAR HUECOS LIBRES ---
            slots_libres = pista.get('slots', [])
            for slot in slots_libres:
                raw_start = slot.get('start_time')
                duration = slot.get('duration', 60) # Por defecto 60, pero leerá 30 si lo hay
                
                # Ajuste Hora (+1h UTC -> España)
                try:
                    dt_utc = datetime.strptime(raw_start[:5], "%H:%M")
                    dt_local = dt_utc + timedelta(hours=1)
                    
                    # CÁLCULO DE BLOQUES EXACTOS (30 min = 1 bloque)
                    # Si duration es 30 -> 30/30 = 1 bloque a borrar
                    # Si duration es 60 -> 60/30 = 2 bloques a borrar
                    bloques = int(duration / 30)
                    
                    for i in range(bloques):
                        t = dt_local + timedelta(minutes=30*i)
                        t_str = t.strftime("%H:%M")
                        
                        # Si ese bloque de 30 min estaba marcado como ocupado, lo borramos (está libre)
                        if t_str in horas_ocupadas:
                            horas_ocupadas.remove(t_str)
                except:
                    continue

            resultados.append({
                "nombre": nombre,
                "horas": horas_ocupadas,
                "total": total_slots_validos
            })

        # Ordenar resultados
        def sort_key(x):
            try: return int(x['nombre'].replace("Pista ", ""))
            except: return 999
        resultados.sort(key=sort_key)

        print("\n📊 INFORME DE OCUPACIÓN (Detectando reservas de 30 min)")
        print("=======================================================")

        for res in resultados:
            print(f"\n🎾 {res['nombre']}:")
            tramos = res['horas']
            
            # Mensajes de estado
            if es_hoy and res['total'] == 0:
                print("   💤 Club cerrado o día finalizado.")
            elif not tramos:
                print("   🟢 LIBRE")
            elif len(tramos) == res['total'] and res['total'] > 0:
                print("   🔴 COMPLETO")
            else:
                # AGRUPADOR VISUAL
                # Si detecta bloques sueltos de 30 min, los mostrará correctamente
                lista_dt = [datetime.strptime(h, "%H:%M") for h in tramos]
                lista_dt.sort()
                
                if lista_dt:
                    ini = lista_dt[0]
                    fin = lista_dt[0] + timedelta(minutes=30)
                    
                    for i in range(1, len(lista_dt)):
                        if lista_dt[i] == fin:
                            fin += timedelta(minutes=30)
                        else:
                            print(f"   🔒 {ini.strftime('%H:%M')} - {fin.strftime('%H:%M')}")
                            ini = lista_dt[i]
                            fin = ini + timedelta(minutes=30)
                    
                    print(f"   🔒 {ini.strftime('%H:%M')} - {fin.strftime('%H:%M')}")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analizar_ocupacion()