import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "bfe49a05-eed7-4948-b83f-b94b8e70ee16" # NUEVO ID DEL CLUB
# FECHA: Calculamos automáticamente la fecha de MAÑANA
#FECHA = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
FECHA = "2025-11-28"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- NUEVO MAPEO DE PISTAS (Pista 1 a 14) ---
MAPEO_PISTAS = {
    "d3be1291-c384-46a0-8eb3-637e3569047c": "Pista 2 ",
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

# --- HORARIO CONFIGURADO ---
def obtener_horario_exacto(fecha_str):
    """Devuelve apertura y cierre según el día."""
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday() # 0=Lunes ... 6=Domingo
    
    # Lunes (0) a Viernes (4)
    if dia_semana <= 4:
        return "09:00", "23:30"
        
    # Sábado (5) y Domingo (6)
    else:
        return "09:00", "22:30"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Definir horario del día
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    dt_obj = datetime.strptime(FECHA, "%Y-%m-%d")
    nombre_dia = dt_obj.strftime("%A") 
    
    print(f"📡 Analizando Club (ID: ...ee16) para el {FECHA} ({nombre_dia})...")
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