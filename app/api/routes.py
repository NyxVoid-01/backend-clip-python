"""
Rutas de la API - Endpoints
"""
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from app.models.schemas import (
    SearchRequest,
    SearchResponse,
    ImageResult,
    HealthResponse
)
from app.services.clip_service import clip_service
from app.services.db_service import db_service
from app.services.translation_service import translation_service
import time
import os
from pathlib import Path

router = APIRouter(prefix="/api/v1", tags=["CLIP Search"])


@router.post(
    "/search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Buscar imágenes por texto",
    description="Busca imágenes similares al texto proporcionado usando CLIP"
)
async def search_images(request: SearchRequest):
    """
    Endpoint principal de búsqueda.
    
    - **query**: Texto de búsqueda (ej: "gato negro durmiendo")
    - **top_k**: Número de resultados (1-50, default: 10)
    
    Returns:
        SearchResponse con lista de imágenes ordenadas por similitud
    """
    start_time = time.time()
    
    try:
        # 1. Verificar que el modelo esté cargado
        if not clip_service.is_loaded():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Modelo CLIP no está disponible"
            )
        
        # 2. Traducir query si está en español
        original_query = request.query
        translated_query = translation_service.translate_to_english(request.query)
        
        # 3. Generar embedding del texto (usando query traducida)
        try:
            text_embedding = clip_service.encode_text(translated_query)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al generar embedding: {str(e)}"
            )
        
        # 3. Buscar en la base de datos
        try:
            results = await db_service.search_similar_images(
                embedding=text_embedding,
                top_k=request.top_k
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Error al consultar base de datos: {str(e)}"
            )
        
        # 4. Formatear respuesta con URL de imagen
        image_results = [
            ImageResult(
                id=r['id'],
                filename=r['filename'],
                category=r['category'],
                path=f"/api/v1/images/{r['category']}/{r['filename']}",
                similarity=r['similarity']
            )
            for r in results
        ]
        
        # Calcular tiempo de búsqueda
        elapsed_time = (time.time() - start_time) * 1000  # a milisegundos
        
        return SearchResponse(
            query=original_query,  # Retornar query original del usuario
            results=image_results,
            total=len(image_results),
            search_time_ms=round(elapsed_time, 2)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error inesperado: {str(e)}"
        )


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Verifica el estado del servicio"
)
async def health_check():
    """
    Verifica que todos los componentes estén funcionando.
    
    Returns:
        HealthResponse con estado de modelo y base de datos
    """
    model_loaded = clip_service.is_loaded()
    db_connected = await db_service.is_connected()
    
    # Determinar estado general
    is_healthy = model_loaded and db_connected
    
    response = HealthResponse(
        status="healthy" if is_healthy else "unhealthy",
        model_loaded=model_loaded,
        db_connected=db_connected,
        model_name=clip_service.get_model_name()
    )
    
    # Si no está healthy, retornar 503
    if not is_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=response.model_dump()
        )
    
    return response


@router.get(
    "/images/{category}/{filename}",
    summary="Servir imagen",
    description="Retorna la imagen solicitada"
)
async def get_image(category: str, filename: str):
    """
    Sirve imágenes desde la carpeta fotos.
    
    - **category**: Categoría de la imagen (ej: 056.dog)
    - **filename**: Nombre del archivo (ej: 056_0046.jpg)
    """
    # Ruta base de las imágenes (fuera del contenedor)
    base_path = Path("/fotos")
    image_path = base_path / category / filename
    
    # Verificar que el archivo existe
    if not image_path.exists() or not image_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Imagen no encontrada: {category}/{filename}"
        )
    
    # Retornar la imagen
    return FileResponse(
        path=str(image_path),
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=31536000"}
    )
