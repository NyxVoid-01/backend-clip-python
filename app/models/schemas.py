"""
Schemas de Pydantic para validación de requests/responses
"""
from pydantic import BaseModel, Field, field_validator
from typing import List


class SearchRequest(BaseModel):
    """Request para búsqueda de imágenes por texto"""
    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Texto de búsqueda",
        examples=["perro corriendo en el parque"]
    )
    top_k: int = Field(
        default=10,
        ge=1,
        le=50,
        description="Número de resultados a retornar"
    )
    
    @field_validator('query')
    @classmethod
    def query_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('La búsqueda no puede estar vacía')
        return v.strip()


class ImageResult(BaseModel):
    """Resultado individual de imagen"""
    id: int = Field(..., description="ID de la imagen")
    filename: str = Field(..., description="Nombre del archivo")
    category: str = Field(..., description="Categoría de la imagen")
    path: str = Field(..., description="Ruta de la imagen")
    similarity: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Similitud con la búsqueda (0-1)"
    )


class SearchResponse(BaseModel):
    """Respuesta de búsqueda"""
    query: str = Field(..., description="Query original")
    results: List[ImageResult] = Field(..., description="Lista de resultados")
    total: int = Field(..., description="Total de resultados retornados")
    search_time_ms: float = Field(..., description="Tiempo de búsqueda en ms")


class ImageSearchResponse(BaseModel):
    """Respuesta de búsqueda por imagen"""
    uploaded_filename: str = Field(..., description="Nombre del archivo subido")
    results: List[ImageResult] = Field(..., description="Lista de resultados")
    total: int = Field(..., description="Total de resultados retornados")
    search_time_ms: float = Field(..., description="Tiempo de búsqueda en ms")


class HealthResponse(BaseModel):
    """Respuesta del health check"""
    status: str = Field(..., description="Estado del servicio: 'healthy' o 'unhealthy'")
    model_loaded: bool = Field(..., description="Si el modelo CLIP está cargado")
    db_connected: bool = Field(..., description="Si la BD está conectada")
    model_name: str = Field(default="", description="Nombre del modelo CLIP")


class ErrorResponse(BaseModel):
    """Respuesta de error estándar"""
    detail: str = Field(..., description="Descripción del error")
    error_code: str = Field(default="", description="Código de error")


class CollectionItem(BaseModel):
    """Item de colección destacada"""
    id: str = Field(..., description="ID único de la colección")
    name: str = Field(..., description="Nombre de la colección")
    category_prefix: str = Field(..., description="Prefijo de categoría")
    count: int = Field(..., description="Número de imágenes en la colección")
    featured_image: str = Field(..., description="URL de imagen destacada")
    description: str = Field(..., description="Descripción de la colección")
    search_query: str = Field(..., description="Query de búsqueda sugerida")


class FeaturedCollectionsResponse(BaseModel):
    """Respuesta de colecciones destacadas"""
    collections: List[CollectionItem] = Field(..., description="Lista de colecciones")
    total_collections: int = Field(..., description="Total de colecciones retornadas")
