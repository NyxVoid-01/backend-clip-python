"""
Script para importar embeddings dentro del contenedor Docker
"""
import pandas as pd
import asyncpg
import asyncio

async def import_data():
    # Cargar parquet
    print("📂 Cargando datos...")
    df = pd.read_parquet('/app/data.parquet')
    print(f"✅ {len(df):,} imágenes")
    
    # Procesar
    embedding_cols = [col for col in df.columns if col.startswith('emb_')]
    print(f"✅ {len(embedding_cols)} dimensiones")
    
    # Conectar
    print("🔌 Conectando...")
    conn = await asyncpg.connect(
        'postgresql://postgres:postgres@postgres:5432/clip_search'
    )
    
    # Limpiar
    await conn.execute("TRUNCATE TABLE images RESTART IDENTITY")
    print("✅ Tabla limpiada")
    
    # Preparar datos
    print(f"📥 Insertando {len(df):,} registros...")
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
        
        if len(rows) >= 100:
            await conn.executemany(
                "INSERT INTO images (filename, category, path, embedding) VALUES ($1, $2, $3, $4::vector)",
                rows
            )
            rows = []
            print(f"   Progreso: {idx+1:,}/{len(df):,}", end='\r')
    
    if rows:
        await conn.executemany(
            "INSERT INTO images (filename, category, path, embedding) VALUES ($1, $2, $3, $4::vector)",
            rows
        )
    
    # Verificar
    total = await conn.fetchval("SELECT COUNT(*) FROM images")
    print(f"\n✅ Total: {total:,}")
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(import_data())
