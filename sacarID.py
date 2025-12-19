import requests

url = "https://playtomic.com/api/clubs/availability"

params = {
    "tenant_id": "8424b0c5-64c6-4516-8ee5-e4ef62c2fb67", 
    "date": "2025-11-28",
    "sport_id": "PADEL"
}

response = requests.get(url, params=params)
pistas = response.json()

print(f"🎾 Número de pistas: {len(pistas)}")
print("\n📋 LISTA COMPLETA DE IDs:")
print("-" * 70)

for i, pista in enumerate(pistas, 1):
    pista_id = pista.get('resource_id', 'Sin ID')
    slots = pista.get('slots', [])
    
    print(f"{i:2d}. ID COMPLETO: {pista_id}")
    print()