"""
Script de ejemplo para probar la API de búsqueda de imágenes
Ejecutar: python scripts/test_api.py
"""
import requests
from typing import List, Dict

# Configuración
API_URL = "http://localhost:8000"


def test_health() -> bool:
    """Probar health check"""
    print("🏥 Probando Health Check...")
    
    try:
        response = requests.get(f"{API_URL}/api/v1/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"   ✅ Estado: {data['status']}")
            print(f"   📦 Modelo: {data['model_name']}")
            print(f"   🔌 BD conectada: {data['db_connected']}")
            return True
        else:
            print(f"   ❌ Error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error de conexión: {e}")
        return False


def test_search(query: str, top_k: int = 5) -> List[Dict]:
    """Probar búsqueda de imágenes"""
    print(f"\n🔍 Buscando: '{query}'")
    
    try:
        response = requests.post(
            f"{API_URL}/api/v1/search",
            json={"query": query, "top_k": top_k},
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            
            print(f"   ⏱️  Tiempo: {data['search_time_ms']:.2f}ms")
            print(f"   📊 Resultados: {data['total']}")
            
            print("\n   🎯 Top resultados:")
            for i, result in enumerate(data['results'][:5], 1):
                print(f"      {i}. {result['filename']}")
                print(f"         Categoría: {result['category']}")
                print(f"         Similitud: {result['similarity']:.3f}")
                print(f"         Path: {result['path']}")
                print()
            
            return data['results']
        else:
            print(f"   ❌ Error: {response.status_code}")
            print(f"   {response.text}")
            return []
            
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return []


def main():
    """Función principal"""
    print("=" * 60)
    print("🚀 PRUEBA DE API - CLIP IMAGE SEARCH")
    print("=" * 60)
    print()
    
    # 1. Verificar salud
    if not test_health():
        print("\n❌ El servicio no está disponible")
        print("💡 Asegúrate de que el backend esté corriendo:")
        print("   uvicorn app.main:app --reload")
        return
    
    # 2. Pruebas de búsqueda
    test_queries = [
        "dog running in park",
        "black cat sleeping",
        "red car",
        "airplane in the sky",
        "coffee cup on table"
    ]
    
    print("\n" + "=" * 60)
    print("🧪 EJECUTANDO PRUEBAS DE BÚSQUEDA")
    print("=" * 60)
    
    for query in test_queries:
        results = test_search(query, top_k=3)
        
        if not results:
            break
    
    print("\n" + "=" * 60)
    print("✅ PRUEBAS COMPLETADAS")
    print("=" * 60)
    print("\n💡 Próximos pasos:")
    print("   1. Visita http://localhost:8000/docs para la documentación")
    print("   2. Integra el frontend con estos endpoints")
    print("   3. Ajusta los parámetros según tus necesidades")


if __name__ == "__main__":
    main()
