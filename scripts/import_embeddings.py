"""
Script para importar embeddings desde archivo Parquet a PostgreSQL
Ejecutar desde la terminal: python scripts/import_embeddings.py
"""
import os
import sys
import asyncio
import pandas as pd
import asyncpg
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# ============================================
# CONFIGURACIÓN
# ============================================

# Ruta al archivo parquet (ajustar según tu ubicación)
PARQUET_FILE = os.getenv(
    'PARQUET_FILE',
    r'c:\Users\anton\Desktop\TAML-1\BÚSQUEDAS\proyecto-clip\data\caltech_5k_embeddings3.parquet'
)

# URL de conexión a PostgreSQL
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://postgres:postgres@localhost:5432/clip_search'
)

# Tamaño de batch para insertar
BATCH_SIZE = 100


# ============================================
# FUNCIONES
# ============================================

async def verify_connection(conn: asyncpg.Connection) -> bool:
    """Verificar que pgvector esté instalado"""
    try:
        result = await conn.fetchval("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        if result != 'vector':
            print("❌ Extensión pgvector no está instalada")
            print("   Ejecuta: CREATE EXTENSION vector;")
            return False
        print("✅ Extensión pgvector detectada")
        return True
    except Exception as e:
        print(f"❌ Error al verificar conexión: {e}")
        return False


async def clear_existing_data(conn: asyncpg.Connection) -> None:
    """Limpiar datos existentes (opcional)"""
    response = input("\n⚠️  ¿Deseas limpiar los datos existentes? (y/N): ")
    if response.lower() == 'y':
        await conn.execute("TRUNCATE TABLE images RESTART IDENTITY")
        print("✅ Tabla limpiada")
    else:
        print("ℹ️  Manteniendo datos existentes")


async def import_embeddings():
    """Función principal de importación"""
    
    print("=" * 60)
    print("🚀 IMPORTACIÓN DE EMBEDDINGS A POSTGRESQL")
    print("=" * 60)
    
    # ============================================
    # 1. CARGAR DATOS DEL PARQUET
    # ============================================
    
    print(f"\n📂 Cargando datos desde: {PARQUET_FILE}")
    
    if not os.path.exists(PARQUET_FILE):
        print(f"❌ Archivo no encontrado: {PARQUET_FILE}")
        print("   Ajusta la variable PARQUET_FILE en el script o .env")
        sys.exit(1)
    
    try:
        df = pd.read_parquet(PARQUET_FILE)
        print(f"✅ Datos cargados: {len(df):,} imágenes")
        print(f"   Columnas: {df.columns.tolist()[:5]}...")
    except Exception as e:
        print(f"❌ Error al cargar parquet: {e}")
        sys.exit(1)
    
    # ============================================
    # 2. EXTRAER EMBEDDINGS Y METADATA
    # ============================================
    
    print("\n🔧 Procesando embeddings...")
    
    # Columnas de embeddings (emb_0 a emb_511)
    embedding_cols = [col for col in df.columns if col.startswith('emb_')]
    
    if len(embedding_cols) != 512:
        print(f"❌ Se esperaban 512 dimensiones, se encontraron {len(embedding_cols)}")
        sys.exit(1)
    
    print(f"✅ Encontradas {len(embedding_cols)} dimensiones de embedding")
    
    # ============================================
    # 3. CONECTAR A POSTGRESQL
    # ============================================
    
    print("\n🔌 Conectando a PostgreSQL...")
    print(f"   URL: {DATABASE_URL.split('@')[1] if '@' in DATABASE_URL else DATABASE_URL}")
    
    try:
        conn = await asyncpg.connect(DATABASE_URL)
        print("✅ Conexión exitosa")
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
        sys.exit(1)
    
    # Verificar pgvector
    if not await verify_connection(conn):
        await conn.close()
        sys.exit(1)
    
    # Opción de limpiar datos
    await clear_existing_data(conn)
    
    # ============================================
    # 4. IMPORTAR DATOS EN BATCHES
    # ============================================
    
    print(f"\n📥 Importando datos (batches de {BATCH_SIZE})...")
    
    inserted_count = 0
    failed_count = 0
    
    # Preparar datos para inserción
    rows_to_insert = []
    
    for idx, row in df.iterrows():
        try:
            # Extraer embedding como lista
            embedding = row[embedding_cols].values.tolist()
            
            # Convertir a string de formato pgvector
            embedding_str = '[' + ','.join(map(str, embedding)) + ']'
            
            # Agregar a batch
            rows_to_insert.append((
                row['filename'],
                row['category'],
                row.get('path', f"{row['category']}/{row['filename']}"),  # path o construirlo
                embedding_str
            ))
            
            # Insertar cuando se complete un batch
            if len(rows_to_insert) >= BATCH_SIZE:
                try:
                    await conn.executemany(
                        """
                        INSERT INTO images (filename, category, path, embedding)
                        VALUES ($1, $2, $3, $4::vector)
                        """,
                        rows_to_insert
                    )
                    inserted_count += len(rows_to_insert)
                    rows_to_insert = []
                    
                    # Mostrar progreso
                    progress = (inserted_count / len(df)) * 100
                    print(f"   Progreso: {inserted_count:,}/{len(df):,} ({progress:.1f}%)", end='\r')
                    
                except Exception as e:
                    print(f"\n⚠️  Error en batch: {e}")
                    failed_count += len(rows_to_insert)
                    rows_to_insert = []
        
        except Exception as e:
            failed_count += 1
            if failed_count <= 5:  # Mostrar solo primeros 5 errores
                print(f"\n⚠️  Error en fila {idx}: {e}")
    
    # Insertar último batch
    if rows_to_insert:
        try:
            await conn.executemany(
                """
                INSERT INTO images (filename, category, path, embedding)
                VALUES ($1, $2, $3, $4::vector)
                """,
                rows_to_insert
            )
            inserted_count += len(rows_to_insert)
        except Exception as e:
            print(f"\n⚠️  Error en último batch: {e}")
            failed_count += len(rows_to_insert)
    
    # ============================================
    # 5. VERIFICAR IMPORTACIÓN
    # ============================================
    
    print("\n\n✅ IMPORTACIÓN COMPLETA")
    print("=" * 60)
    
    total_in_db = await conn.fetchval("SELECT COUNT(*) FROM images")
    
    print(f"📊 Total en BD: {total_in_db:,}")
    print(f"✅ Insertados: {inserted_count:,}")
    print(f"⚠️  Fallidos: {failed_count:,}")
    
    # Mostrar ejemplos
    print("\n👀 Ejemplos de datos en BD:")
    examples = await conn.fetch(
        "SELECT id, filename, category FROM images LIMIT 5"
    )
    for row in examples:
        print(f"   ID: {row['id']}, Archivo: {row['filename']}, Categoría: {row['category']}")
    
    # ============================================
    # 6. CERRAR CONEXIÓN
    # ============================================
    
    await conn.close()
    
    print("\n" + "=" * 60)
    print("✅ PROCESO COMPLETADO")
    print("=" * 60)
    print("\n💡 Siguiente paso: Inicia el backend con 'uvicorn app.main:app'\n")


# ============================================
# EJECUTAR
# ============================================

if __name__ == "__main__":
    asyncio.run(import_embeddings())
