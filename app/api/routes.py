"""
Rutas de la API - Endpoints
"""
from fastapi import APIRouter, HTTPException, status, File, UploadFile, Query
from app.models.schemas import (
    SearchRequest,
    SearchResponse,
    ImageResult,
    ImageSearchResponse,
    HealthResponse,
    CollectionItem,
    FeaturedCollectionsResponse
)
from app.services.clip_service import clip_service
from app.services.db_service import db_service
from app.services.translation_service import translation_service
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
        
        # 4. Formatear respuesta con URL de Cloudinary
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


@router.post(
    "/search-by-image",
    response_model=ImageSearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Buscar imágenes por imagen",
    description="Busca imágenes similares a la imagen subida usando CLIP"
)
async def search_by_image(
    file: UploadFile = File(..., description="Imagen a buscar (JPG, PNG, etc.)"),
    top_k: int = 6
):
    """
    Endpoint de búsqueda por imagen.
    
    - **file**: Archivo de imagen (JPG, PNG, WebP, etc.)
    - **top_k**: Número de resultados (1-50, default: 6)
    
    Returns:
        ImageSearchResponse con lista de imágenes similares
    """
    start_time = time.time()
    
    try:
        # 1. Validar formato de archivo
        allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
        if file.content_type not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Formato de imagen no soportado. Usa: JPG, PNG o WebP. Recibido: {file.content_type}"
            )
        
        # 2. Validar tamaño (máximo 10MB)
        contents = await file.read()
        max_size = 10 * 1024 * 1024  # 10MB
        if len(contents) > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Imagen demasiado grande. Máximo 10MB, recibido: {len(contents) / 1024 / 1024:.2f}MB"
            )
        
        # 3. Verificar que el modelo esté cargado
        if not clip_service.is_loaded():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Modelo CLIP no está disponible"
            )
        
        # 4. Generar embedding de la imagen
        try:
            image_embedding = clip_service.encode_image(contents)
            print(f"🖼️  Procesada imagen: {file.filename} ({len(contents) / 1024:.2f} KB)")
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Error al procesar imagen: {str(e)}"
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error al generar embedding: {str(e)}"
            )
        
        # 5. Buscar en la base de datos
        try:
            results = await db_service.search_similar_images(
                embedding=image_embedding,
                top_k=top_k
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Error al consultar base de datos: {str(e)}"
            )
        
        # 6. Formatear respuesta con URL de Cloudinary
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
        
        return ImageSearchResponse(
            uploaded_filename=file.filename or "unknown.jpg",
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


def format_category_name(category: str) -> dict:
    """
    Genera nombre, descripción y query de búsqueda para una categoría.
    
    Args:
        category: Código de categoría (ej: "056.dog" o "145.motorbikes-101")
        
    Returns:
        Dict con name, desc y query
    """
    # Mapeo manual para categorías comunes que necesitan mejor traducción
    manual_mapping = {
        "056.dog": {"name": "Perros", "desc": "Perros y mascotas", "query": "perros, mascotas, cachorros"},
        "064.elephant-101": {"name": "Elefantes", "desc": "Elefantes y fauna africana", "query": "elefantes, animales, safari"},
        "105.horse": {"name": "Caballos", "desc": "Caballos y equinos", "query": "caballos, equinos, animales"},
        "145.motorbikes-101": {"name": "Motocicletas", "desc": "Motocicletas y vehículos de dos ruedas", "query": "motocicletas, motos, vehículos"},
        "251.airplanes-101": {"name": "Aviones", "desc": "Aviones y aeronaves", "query": "aviones, aeronaves, aviación"},
        "253.faces-easy-101": {"name": "Rostros", "desc": "Rostros y retratos de personas", "query": "rostros, caras, personas, retratos"},
        "257.clutter": {"name": "Variados", "desc": "Objetos y escenas variadas", "query": "objetos, variedad, misc"},
        "232.t-shirt": {"name": "Camisetas", "desc": "Camisetas y ropa", "query": "camisetas, ropa, vestimenta"},
        "096.hammock": {"name": "Hamacas", "desc": "Hamacas y descanso al aire libre", "query": "hamacas, descanso, jardín"},
        "011.billiards": {"name": "Billar", "desc": "Mesas de billar y juegos", "query": "billar, pool, juegos"},
        "008.bathtub": {"name": "Baños", "desc": "Bañeras y accesorios de baño", "query": "bañeras, baños, sanitarios"},
        "126.ladder": {"name": "Escaleras", "desc": "Escaleras y herramientas", "query": "escaleras, herramientas, construcción"},
    }
    
    # Si está en el mapeo manual, usarlo
    if category in manual_mapping:
        return manual_mapping[category]
    
    # Si no, generar automáticamente
    # Extraer el nombre después del punto
    if '.' in category:
        name_part = category.split('.', 1)[1]
    else:
        name_part = category
    
    # Limpiar el nombre: remover números y guiones, capitalizar
    name_cleaned = name_part.replace('-101', '').replace('-', ' ').strip()
    name_formatted = ' '.join(word.capitalize() for word in name_cleaned.split())
    
    # Generar descripción y query
    desc = f"Colección de imágenes de {name_cleaned}"
    query = name_cleaned.replace(' ', ', ')
    
    return {"name": name_formatted, "desc": desc, "query": query}


@router.get(
    "/collections/featured",
    response_model=FeaturedCollectionsResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener colecciones destacadas",
    description="Retorna las categorías más populares con imágenes representativas"
)
async def get_featured_collections(
    limit: int = Query(default=4, ge=1, le=20, description="Número de colecciones a retornar")
):
    """
    Retorna las colecciones destacadas con una imagen representativa de cada una.
    
    - **limit**: Número de colecciones (1-20, default: 4)
    
    Returns:
        FeaturedCollectionsResponse con lista de colecciones
    """
    try:
        # Obtener datos de la base de datos
        collections_data = await db_service.get_featured_collections(limit=limit)
        
        # Formatear resultados
        collections = []
        for item in collections_data:
            category = item['category']
            
            # Obtener información formateada de la categoría
            info = format_category_name(category)
            
            collections.append(
                CollectionItem(
                    id=category,
                    name=info["name"],
                    category_prefix=category,
                    count=item['count'],
                    featured_image=item['featured_image'],
                    description=info["desc"],
                    search_query=info["query"]
                )
            )
        
        return FeaturedCollectionsResponse(
            collections=collections,
            total_collections=len(collections)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener colecciones: {str(e)}"
        )


@router.get(
    "/trending",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener imágenes trending",
    description="Retorna imágenes populares/trending del día de diferentes categorías"
)
async def get_trending_images(
    limit: int = Query(default=10, ge=1, le=50, description="Número de imágenes trending a retornar")
):
    """
    Retorna imágenes trending/populares del día.
    
    Selecciona imágenes diversas de diferentes categorías de forma aleatoria
    para mostrar contenido variado y atractivo.
    
    - **limit**: Número de imágenes (1-50, default: 10)
    
    Returns:
        SearchResponse con lista de imágenes trending
    """
    start_time = time.time()
    
    try:
        # Obtener imágenes trending de la base de datos
        results = await db_service.get_trending_images(limit=limit)
        
        # Formatear respuesta con URL de Cloudinary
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
            query="trending",
            results=image_results,
            total=len(image_results),
            search_time_ms=round(elapsed_time, 2)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener imágenes trending: {str(e)}"
        )
