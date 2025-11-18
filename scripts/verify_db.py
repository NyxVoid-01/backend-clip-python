"""
Script de utilidad para verificar la configuración de la base de datos
"""
import asyncio
import asyncpg
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')


async def check_database():
    """Verificar configuración de PostgreSQL y pgvector"""
    
    print("=" * 60)
    print("🔍 VERIFICACIÓN DE BASE DE DATOS")
    print("=" * 60)
    
    try:
        print("\n1️⃣ Conectando a la base de datos...")
        conn = await asyncpg.connect(DATABASE_URL)
        print("   ✅ Conexión exitosa")
        
        # Verificar pgvector
        print("\n2️⃣ Verificando extensión pgvector...")
        result = await conn.fetchval(
            "SELECT extname FROM pg_extension WHERE extname = 'vector'"
        )
        if result == 'vector':
            print("   ✅ Extensión pgvector instalada")
        else:
            print("   ❌ Extensión pgvector NO encontrada")
            print("   💡 Ejecuta: CREATE EXTENSION vector;")
            await conn.close()
            return
        
        # Verificar tabla images
        print("\n3️⃣ Verificando tabla 'images'...")
        table_exists = await conn.fetchval(
            """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'images'
            )
            """
        )
        if table_exists:
            print("   ✅ Tabla 'images' existe")
            
            # Contar registros
            count = await conn.fetchval("SELECT COUNT(*) FROM images")
            print(f"   📊 Total de imágenes: {count:,}")
            
            if count > 0:
                # Mostrar ejemplo
                example = await conn.fetchrow(
                    "SELECT id, filename, category FROM images LIMIT 1"
                )
                print("\n   👀 Ejemplo de registro:")
                print(f"      ID: {example['id']}")
                print(f"      Filename: {example['filename']}")
                print(f"      Category: {example['category']}")
        else:
            print("   ❌ Tabla 'images' NO existe")
            print("   💡 Ejecuta: psql -U postgres -d clip_search -f scripts/init.sql")
        
        # Verificar índices
        print("\n4️⃣ Verificando índices...")
        indexes = await conn.fetch(
            """
            SELECT indexname 
            FROM pg_indexes 
            WHERE tablename = 'images'
            """
        )
        if indexes:
            print("   ✅ Índices encontrados:")
            for idx in indexes:
                print(f"      - {idx['indexname']}")
        else:
            print("   ⚠️  No se encontraron índices")
        
        await conn.close()
        
        print("\n" + "=" * 60)
        print("✅ VERIFICACIÓN COMPLETA")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Verifica:")
        print("   1. PostgreSQL está corriendo")
        print("   2. DATABASE_URL en .env es correcta")
        print("   3. La base de datos 'clip_search' existe")


if __name__ == "__main__":
    asyncio.run(check_database())
