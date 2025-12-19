import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "da7b9285-43b3-11e8-8674-52540049669c"  # Nuevo Club
# FECHA: Mañana automáticamente
#FECHA = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
FECHA = "2025-11-28"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- NUEVO MAPEO DE PISTAS ---
MAPEO_PISTAS = {
    "2ffaa3ad-de0a-4741-a52d-004babe33bf5": "Pista 2",
    "eb7e491c-946f-4877-b185-a78d7a387312": "Pista 6",
    "ce6b2413-e3d8-4d0b-a3b9-df5e627f7ddc": "Pista 3",
    "41a4fc33-89f7-470c-b912-3b29e0e8940c": "Pista 5",
    "b0ad919e-384b-42b5-99c3-47944dd36284": "Pista 4",
    "91be3fbd-893b-499f-8dbd-c8d7333cf4cc": "Pista 1"
}

# --- HORARIO ESPECÍFICO ---
def obtener_horario_exacto(fecha_str):
    """Devuelve apertura y cierre según el día."""
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday() # 0=Lunes ... 6=Domingo
    
    # Lunes (0) a Viernes (4) -> 09:00 a 00:00
    if dia_semana <= 4:
        # Usamos 23:59 para que el bucle incluya el turno de las 23:30
        return "09:00", "23:59"
        
    # Sábado (5) y Domingo (6) -> 09:00 a 22:30
    else:
        return "09:00", "22:30"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Definir horario del día
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    dt_obj = datetime.strptime(FECHA, "%Y-%m-%d")
    nombre_dia = dt_obj.strftime("%A") 
    
    # Ajuste visual para el print (si es 23:59 mostramos 00:00)
    cierre_visual = "00:00" if CIERRE == "23:59" else CIERRE
    
    print(f"📡 Analizando Club (ID: ...669c) para el {FECHA} ({nombre_dia})...")
    print(f"🕒 Horario aplicado hoy: {APERTURA} - {cierre_visual}")
    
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
            # Truco para manejar cierre a medianoche o normal
            if CIERRE == "23:59":
                 # Creamos un datetime para el final del día
                 fin = actual.replace(hour=23, minute=59)
            else:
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
                        # Si la hora calculada está en nuestra lista (por ejemplo 00:00), la quitamos
                        # Nota: Si el turno pasa de medianoche, t_str podría ser del día siguiente,
                        # pero como nuestra lista horas_ocupadas solo tiene strings HH:MM, 
                        # debemos tener cuidado con el cambio de día.
                        # Para este script simple, asumimos que no cruza de día en el string.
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
                lista_dt = []
                for h in tramos:
                    # Truco: Si es 00:00 o 00:30, lo tratamos como hora del día siguiente para ordenar
                    if h.startswith("00:"):
                         # Esto es solo para ordenar visualmente si hiciera falta
                         pass
                    lista_dt.append(datetime.strptime(h, "%H:%M"))
                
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
                    
                    # Imprimir último
                    # Si termina a las 00:00, mostramos 00:00
                    fin_str = fin.strftime('%H:%M')
                    if fin_str == "00:00": fin_str = "00:00 (Cierre)"
                    print(f"   🔒 {ini.strftime('%H:%M')} - {fin_str}")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analizar_ocupacion()