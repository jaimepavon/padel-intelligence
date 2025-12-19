import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "da7ab727-43b3-11e8-8674-52540049669c" # Nuevo Club
# FECHA: Calculamos automáticamente la fecha de MAÑANA
#FECHA = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
FECHA = "2025-11-29"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- NUEVO MAPEO DE PISTAS (Según tu orden) ---
MAPEO_PISTAS = {
    "2a669603-4b91-4e80-b108-5a916132d05b": "Pista 1",
    "45081fda-e176-4fc7-b3ab-9a238cca3b9c": "Pista 3",
    "56513089-7634-4569-9853-91962a4436e3": "Pista 5",
    "1c56ea5d-2b39-4b6b-ad7c-f793361d8b69": "Pista 6",
    "44fcabee-4028-40ea-8f42-e8016292acf6": "Pista 4",
    "b39d6a3d-f26b-4904-bee4-ae5040d7f832": "Pista 2",
    "603f39ff-aed9-41e5-bb57-3217e180326e": "Pista 7"
}

# --- NUEVO HORARIO CONFIGURADO ---
def obtener_horario_exacto(fecha_str):
    """Devuelve apertura y cierre según el nuevo horario."""
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday() # 0=Lunes ... 6=Domingo
    
    # Lunes (0) a Viernes (4)
    if dia_semana <= 4:
        return "10:00", "23:30"
    # Sábado (5) y Domingo (6)
    else:
        return "09:00", "22:00"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Definir horario del día
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    dt_obj = datetime.strptime(FECHA, "%Y-%m-%d")
    nombre_dia = dt_obj.strftime("%A") 
    
    print(f"📡 Analizando Nuevo Club para el {FECHA} ({nombre_dia})...")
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