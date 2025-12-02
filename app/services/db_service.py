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
                        image_name as filename,
                        category,
                        image_url as path,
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
    
    @classmethod
    async def get_featured_collections(cls, limit: int = 4) -> List[Dict]:
        """
        Obtener colecciones destacadas agrupadas por categoría.
        
        Args:
            limit: Número de colecciones a retornar
            
        Returns:
            Lista de diccionarios con información de las colecciones
            
        Raises:
            RuntimeError: Si no hay conexión a la BD
        """
        if cls._pool is None:
            raise RuntimeError("Pool de conexiones no inicializado")
        
        try:
            async with cls._pool.acquire() as conn:
                # Query para obtener categorías con más imágenes y una imagen representativa
                query = """
                    WITH category_stats AS (
                        SELECT 
                            category,
                            COUNT(*) as image_count,
                            (array_agg(image_url ORDER BY RANDOM()))[1] as featured_image
                        FROM images
                        GROUP BY category
                        ORDER BY image_count DESC
                        LIMIT $1
                    )
                    SELECT 
                        category,
                        image_count,
                        featured_image
                    FROM category_stats
                """
                
                rows = await conn.fetch(query, limit)
                
                # Convertir a lista de diccionarios
                results = [
                    {
                        'category': row['category'],
                        'count': row['image_count'],
                        'featured_image': row['featured_image']
                    }
                    for row in rows
                ]
                
                return results
                
        except Exception as e:
            print(f"❌ Error al obtener colecciones: {e}")
            raise
    
    @classmethod
    async def get_trending_images(cls, limit: int = 10) -> List[Dict]:
        """
        Obtener imágenes trending/populares de forma diversa.
        Selecciona una imagen aleatoria por categoría para mayor variedad.
        
        Args:
            limit: Número de imágenes a retornar
            
        Returns:
            Lista de diccionarios con información de las imágenes
            
        Raises:
            RuntimeError: Si no hay conexión a la BD
        """
        if cls._pool is None:
            raise RuntimeError("Pool de conexiones no inicializado")
        
        try:
            async with cls._pool.acquire() as conn:
                # Query para obtener imágenes diversas (una por categoría aleatoria)
                query = """
                    WITH ranked_images AS (
                        SELECT 
                            id,
                            image_name,
                            category,
                            image_url,
                            ROW_NUMBER() OVER (PARTITION BY category ORDER BY RANDOM()) as rn
                        FROM images
                    )
                    SELECT 
                        id,
                        image_name as filename,
                        category,
                        image_url as path
                    FROM ranked_images
                    WHERE rn = 1
                    ORDER BY RANDOM()
                    LIMIT $1
                """
                
                rows = await conn.fetch(query, limit)
                
                # Convertir a lista de diccionarios
                # Usar similarity fijo de 0.9 para trending
                results = [
                    {
                        'id': row['id'],
                        'filename': row['filename'],
                        'category': row['category'],
                        'path': row['path'],
                        'similarity': 0.9
                    }
                    for row in rows
                ]
                
                return results
                
        except Exception as e:
            print(f"❌ Error al obtener imágenes trending: {e}")
            raise


# Instancia global del servicio
db_service = DatabaseService()
