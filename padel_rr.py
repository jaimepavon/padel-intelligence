import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "d215ce61-7526-48e7-bfa1-d6ca3b58f7ab" # ID del nuevo club
# FECHA: Calculamos automáticamente la fecha de MAÑANA
#FECHA = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
FECHA = "2025-12-03"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- NUEVO MAPEO DE PISTAS ---
MAPEO_PISTAS = {
    "ed32ed5b-435e-43f8-a51b-20126c9b55b3": "Pista 2",
    "dcbdef4e-fe3c-411c-bb04-cc75394b4897": "Pista 4",
    "c0407ab1-0a86-4098-b1e0-fe96be920db5": "Pista 5",
    "fb5a39e8-8b51-42eb-9190-1ba236ad9d6a": "Pista 6",
    "d3a35113-65cf-4e23-a732-7d5df7902162": "Pista 1",
    "6a487789-9041-465c-9462-da0a77cea284": "Pista 3"
}

# --- HORARIO COMPLEJO (Lunes diferente a Martes-Viernes) ---
def obtener_horario_exacto(fecha_str):
    """Devuelve apertura y cierre según el día exacto."""
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday() # 0=Lunes ... 6=Domingo
    
    # Lunes (0)
    if dia_semana == 0:
        return "10:00", "23:30"
    
    # Martes (1) a Viernes (4)
    elif dia_semana <= 4:
        return "08:00", "23:30"
        
    # Sábado (5) y Domingo (6)
    else:
        return "09:00", "22:30"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Definir horario del día
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    dt_obj = datetime.strptime(FECHA, "%Y-%m-%d")
    nombre_dia = dt_obj.strftime("%A") 
    
    print(f"📡 Analizando Club (ID: ...f7ab) para el {FECHA} ({nombre_dia})...")
    print(f"🕒 Horario aplicado hoy: {APERTURA} - {CIERRE}")
    
    try:
        # 2. Descargar datos API
        resp = requests.get(URL_AVAILABILITY, headers=HEADERS, params={
            "tenant_id": TENANT_ID, "date": FECHA, "sport_id": "PADEL"
        })
        data = resp.json()
        lista_pistas = data if isinstance(data, list) else data.get('data', [])

        resultados = []

        # 3. Procesar pista por pista
        for pista in lista_pistas:
            rid = pista.get('resource_id')
            nombre = MAPEO_PISTAS.get(rid, f"ID {rid}") 

            # A. Generar Parrilla Teórica
            horas_ocupadas = []
            actual = datetime.strptime(APERTURA, "%H:%M")
            fin = datetime.strptime(CIERRE, "%H:%M")
            
            while actual < fin:
                horas_ocupadas.append(actual.strftime("%H:%M"))
                actual += timedelta(minutes=30)
            
            total_slots_dia = len(horas_ocupadas)

            # B. Restar huecos libres (API)
            slots_libres = pista.get('slots', [])
            for slot in slots_libres:
                raw_start = slot.get('start_time')
                duration = slot.get('duration', 60)
                
                # Ajuste +1 Hora (UTC -> España)
                try:
                    dt_utc = datetime.strptime(raw_start[:5], "%H:%M")
                    dt_local = dt_utc + timedelta(hours=1)
                    
                    # Calcular cuántos bloques de 30 min quitar
                    bloques = int(duration / 30)
                    
                    for i in range(bloques):
                        t = dt_local + timedelta(minutes=30*i)
                        t_str = t.strftime("%H:%M")
                        if t_str in horas_ocupadas:
                            horas_ocupadas.remove(t_str)
                except:
                    continue

            # C. Guardar resultado
            resultados.append({
                "nombre": nombre,
                "horas": horas_ocupadas,
                "total": total_slots_dia
            })

        # 4. Ordenar numéricamente (Pista 1, 2, 3...)
        def sort_key(x):
            try: return int(x['nombre'].replace("Pista ", ""))
            except: return 999
        resultados.sort(key=sort_key)

        # 5. Imprimir Informe Bonito
        print("\n📊 INFORME DE PISTAS OCUPADAS")
        print("=============================")

        for res in resultados:
            print(f"\n🎾 {res['nombre']}:")
            tramos = res['horas']
            
            if not tramos:
                print("   🟢 LIBRE (0% Ocupación)")
            elif len(tramos) == res['total']:
                print("   🔴 COMPLETO (100% Ocupación)")
            else:
                # Agrupar intervalos consecutivos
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