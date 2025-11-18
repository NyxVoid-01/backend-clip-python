"""
Servicio de Base de Datos - Operaciones con PostgreSQL y pgvector
"""
import asyncpg
from typing import List, Dict, Optional
from app.config import get_settings

settings = get_settings()


class DatabaseService:
    """
    Servicio para manejar conexiones y queries a PostgreSQL.
    Usa asyncpg para operaciones asíncronas eficientes.
    """
    
    _pool: Optional[asyncpg.Pool] = None
    
    @classmethod
    async def create_pool(cls) -> None:
        """
        Crear pool de conexiones a PostgreSQL.
        Se ejecuta una vez al iniciar la aplicación.
        """
        if cls._pool is not None:
            print("⚠️  Pool de conexiones ya existe")
            return
        
        try:
            print("🔄 Creando pool de conexiones a PostgreSQL...")
            
            cls._pool = await asyncpg.create_pool(
                dsn=settings.DATABASE_URL,
                min_size=5,
                max_size=20,
                command_timeout=30
            )
            
            print("✅ Pool de conexiones creado")
            
        except Exception as e:
            print(f"❌ Error al crear pool: {e}")
            raise
    
    @classmethod
    async def close_pool(cls) -> None:
        """Cerrar pool de conexiones"""
        if cls._pool is not None:
            await cls._pool.close()
            cls._pool = None
            print("🗑️  Pool de conexiones cerrado")
    
    @classmethod
    async def is_connected(cls) -> bool:
        """Verificar conexión a la base de datos"""
        if cls._pool is None:
            return False
        
        try:
            async with cls._pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            return True
        except Exception:
            return False
    
    @classmethod
    async def search_similar_images(
        cls,
        embedding: List[float],
        top_k: int = 10
    ) -> List[Dict]:
        """
        Buscar imágenes similares usando pgvector.
        
        Args:
            embedding: Vector de 512 dimensiones normalizado
            top_k: Número de resultados a retornar
            
        Returns:
            Lista de diccionarios con información de las imágenes
            
        Raises:
            RuntimeError: Si no hay conexión a la BD
        """
        if cls._pool is None:
            raise RuntimeError("Pool de conexiones no inicializado")
        
        try:
            async with cls._pool.acquire() as conn:
                # Query con pgvector - similitud coseno
                # 1 - (embedding <=> query) convierte distancia a similitud
                query = """
                    SELECT 
                        id,
                        filename,
                        category,
                        path,
                        1 - (embedding <=> $1::vector) as similarity
                    FROM images
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2
                """
                
                # Convertir lista a string de formato pgvector
                embedding_str = '[' + ','.join(map(str, embedding)) + ']'
                
                # Ejecutar query
                rows = await conn.fetch(query, embedding_str, top_k)
                
                # Convertir a lista de diccionarios
                results = [
                    {
                        'id': row['id'],
                        'filename': row['filename'],
                        'category': row['category'],
                        'path': row['path'],
                        'similarity': float(row['similarity'])
                    }
                    for row in rows
                ]
                
                return results
                
        except Exception as e:
            print(f"❌ Error en búsqueda de imágenes: {e}")
            raise


# Instancia global del servicio
db_service = DatabaseService()
