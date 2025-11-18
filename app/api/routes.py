"""
Rutas de la API - Endpoints
"""
from fastapi import APIRouter, HTTPException, status
from app.models.schemas import (
    SearchRequest,
    SearchResponse,
    ImageResult,
    HealthResponse
)
from app.services.clip_service import clip_service
from app.services.db_service import db_service
import time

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
        
        # 2. Generar embedding del texto
        try:
            text_embedding = clip_service.encode_text(request.query)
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
        
        # 4. Formatear respuesta
        image_results = [
            ImageResult(
                id=r['id'],
                filename=r['filename'],
                category=r['category'],
                path=r['path'],
                similarity=r['similarity']
            )
            for r in results
        ]
        
        # Calcular tiempo de búsqueda
        elapsed_time = (time.time() - start_time) * 1000  # a milisegundos
        
        return SearchResponse(
            query=request.query,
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
