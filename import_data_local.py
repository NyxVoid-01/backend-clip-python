"""
Script simplificado para importar embeddings usando psycopg2 (síncrono)
Ejecutar: python import_data_local.py
"""
import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch

# Configuración
PARQUET_FILE = r'c:\Users\anton\Desktop\TAML-1\BÚSQUEDAS\proyecto-clip\data\caltech_5k_embeddings3.parquet'

# Parsear DATABASE_URL desde variables de entorno o usar default
DATABASE_CONFIG = {
    'dbname': 'clip_search',
    'user': 'postgres',
    'password': 'postgres',
    'host': 'localhost',
    'port': '5432'
}

print("=" * 60)
print("🚀 IMPORTACIÓN DE EMBEDDINGS A POSTGRESQL")
print("=" * 60)

# 1. Cargar parquet
print(f"\n📂 Cargando datos desde parquet...")
if not os.path.exists(PARQUET_FILE):
    print(f"❌ Archivo no encontrado: {PARQUET_FILE}")
    exit(1)

df = pd.read_parquet(PARQUET_FILE)
print(f"✅ Datos cargados: {len(df):,} imágenes")

# 2. Procesar embeddings
print("\n🔧 Procesando embeddings...")
embedding_cols = [col for col in df.columns if col.startswith('emb_')]
print(f"✅ Encontradas {len(embedding_cols)} dimensiones")

# 3. Conectar a PostgreSQL
print("\n🔌 Conectando a PostgreSQL...")
try:
    conn = psycopg2.connect(
        dbname='clip_search',
        user='postgres',
        password='postgres',
        host='localhost',
        port='5432'
    )
    cur = conn.cursor()
    print("✅ Conexión exitosa")
except Exception as e:
    print(f"❌ Error: {e}")
    print("💡 Verifica que PostgreSQL esté corriendo en Docker")
    exit(1)

# 4. Verificar extensión pgvector
cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector'")
if cur.fetchone():
    print("✅ Extensión pgvector detectada")
else:
    print("❌ pgvector no instalada")
    exit(1)

# 5. Limpiar datos existentes (opcional)
response = input("\n⚠️  ¿Limpiar datos existentes? (y/N): ")
if response.lower() == 'y':
    cur.execute("TRUNCATE TABLE images RESTART IDENTITY")
    conn.commit()
    print("✅ Tabla limpiada")

# 6. Preparar datos
print(f"\n📥 Preparando {len(df):,} registros...")
rows = []

for idx, row in df.iterrows():
    embedding = row[embedding_cols].values.tolist()
    embedding_str = '[' + ','.join(map(str, embedding)) + ']'
    
    rows.append((
        row['filename'],
        row['category'],
        row.get('path', f"{row['category']}/{row['filename']}"),
        embedding_str
    ))

# 7. Insertar en batches
print("\n📥 Insertando datos...")
BATCH_SIZE = 100
inserted = 0

for i in range(0, len(rows), BATCH_SIZE):
    batch = rows[i:i+BATCH_SIZE]
    execute_batch(
        cur,
        "INSERT INTO images (filename, category, path, embedding) VALUES (%s, %s, %s, %s::vector)",
        batch
    )
    inserted += len(batch)
    progress = (inserted / len(rows)) * 100
    print(f"   Progreso: {inserted:,}/{len(rows):,} ({progress:.1f}%)", end='\r')

conn.commit()

# 8. Verificar
print("\n\n✅ IMPORTACIÓN COMPLETA")
print("=" * 60)

cur.execute("SELECT COUNT(*) FROM images")
total = cur.fetchone()[0]
print(f"📊 Total en BD: {total:,}")

cur.execute("SELECT id, filename, category FROM images LIMIT 3")
print("\n👀 Ejemplos:")
for row in cur.fetchall():
    print(f"   ID: {row[0]}, Archivo: {row[1]}, Categoría: {row[2]}")

cur.close()
conn.close()

print("\n" + "=" * 60)
print("✅ PROCESO COMPLETADO")
print("=" * 60)
print("\n💡 Prueba la API: http://localhost:8000/docs")
