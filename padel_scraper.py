import requests
import json
from datetime import datetime, timedelta

# ================= CONFIGURACIÓN =================
TENANT_ID = "0a0c8c8c-5246-40b3-a50f-180635ca4554" 
# FECHA: Puedes poner "2025-11-28" o dejar que calcule mañana automáticamente
#FECHA = (datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')
FECHA = "2025-11-29"

URL_AVAILABILITY = "https://playtomic.com/api/clubs/availability"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# --- TUS NOMBRES DE PISTAS ---
MAPEO_PISTAS = {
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

# --- TU HORARIO CONFIRMADO ---
def obtener_horario_exacto(fecha_str):
    """Devuelve apertura y cierre según si es finde o diario."""
    dt = datetime.strptime(fecha_str, "%Y-%m-%d")
    dia_semana = dt.weekday() # 0=Lunes ... 6=Domingo
    
    # Lunes (0) a Viernes (4)
    if dia_semana <= 4:
        return "09:00", "23:00"
    # Sábado (5) y Domingo (6)
    else:
        return "09:00", "22:00"

# ================= LÓGICA PRINCIPAL =================
def analizar_ocupacion():
    # 1. Definir horario del día
    APERTURA, CIERRE = obtener_horario_exacto(FECHA)
    
    dt_obj = datetime.strptime(FECHA, "%Y-%m-%d")
    nombre_dia = dt_obj.strftime("%A") # Nombre del día en inglés
    
    print(f"📡 Analizando Padel Solana para el {FECHA} ({nombre_dia})...")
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
            nombre = MAPEO_PISTAS.get(rid, f"ID {rid}") # Usar mapeo

            # A. Generar Parrilla Teórica (Bloques de 30 min)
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
                dt_utc = datetime.strptime(raw_start[:5], "%H:%M")
                dt_local = dt_utc + timedelta(hours=1)
                
                # Calcular cuántos bloques de 30 min quitar
                bloques = int(duration / 30)
                
                for i in range(bloques):
                    t = dt_local + timedelta(minutes=30*i)
                    t_str = t.strftime("%H:%M")
                    if t_str in horas_ocupadas:
                        horas_ocupadas.remove(t_str)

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
                # Ejemplo: Si tiene 10:00, 10:30, 11:00 -> Imprime "10:00 - 11:30"
                lista_dt = [datetime.strptime(h, "%H:%M") for h in tramos]
                lista_dt.sort()
                
                if lista_dt:
                    ini = lista_dt[0]
                    fin = lista_dt[0] + timedelta(minutes=30)
                    
                    for i in range(1, len(lista_dt)):
                        # Si el bloque actual empieza donde acaba el anterior, es continuo
                        if lista_dt[i] == fin:
                            fin += timedelta(minutes=30)
                        else:
                            # Hubo un salto, imprimimos el bloque anterior
                            print(f"   🔒 {ini.strftime('%H:%M')} - {fin.strftime('%H:%M')}")
                            ini = lista_dt[i]
                            fin = ini + timedelta(minutes=30)
                    
                    # Imprimir el último bloque pendiente
                    print(f"   🔒 {ini.strftime('%H:%M')} - {fin.strftime('%H:%M')}")

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    analizar_ocupacion()