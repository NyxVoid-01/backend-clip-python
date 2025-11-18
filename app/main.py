"""
Entry point de la aplicación FastAPI
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.config import get_settings
from app.api.routes import router
from app.services.clip_service import clip_service
from app.services.db_service import db_service

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manejo del ciclo de vida de la aplicación.
    - startup: Carga modelo CLIP y crea pool de BD
    - shutdown: Libera recursos
    """
    # STARTUP
    print("=" * 60)
    print("🚀 Iniciando CLIP Image Search API")
    print("=" * 60)
    
    try:
        # Cargar modelo CLIP
        clip_service.load_model()
        
        # Crear pool de conexiones a BD
        await db_service.create_pool()
        
        print("✅ API lista para recibir requests")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error al iniciar la aplicación: {e}")
        raise
    
    yield  # La aplicación está corriendo
    
    # SHUTDOWN
    print("\n" + "=" * 60)
    print("👋 Cerrando CLIP Image Search API")
    print("=" * 60)
    
    try:
        # Cerrar pool de BD
        await db_service.close_pool()
        
        # Descargar modelo CLIP
        clip_service.unload_model()
        
        print("✅ Recursos liberados correctamente")
        
    except Exception as e:
        print(f"⚠️  Error al cerrar: {e}")
    
    print("=" * 60)


# Crear aplicación FastAPI
app = FastAPI(
    title="CLIP Image Search API",
    description="API para búsqueda de imágenes por texto usando CLIP",
    version="1.0.0",
    lifespan=lifespan
)

# Configurar CORS
cors_origins = settings.CORS_ORIGINS.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins if cors_origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar rutas
app.include_router(router)


@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz - información de la API"""
    return {
        "name": "CLIP Image Search API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "search": "/api/v1/search",
            "health": "/api/v1/health",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=False  # Desactivar en producción
    )
