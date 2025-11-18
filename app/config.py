"""
Configuración de la aplicación - Variables de entorno
"""
import os
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Configuración centralizada de la aplicación.
    Lee variables de .env automáticamente.
    """
    
    # Database
    DATABASE_URL: str
    
    # CLIP Model
    MODEL_NAME: str = "ViT-B/32"
    DEVICE: str = "cpu"  # "cpu" o "cuda"
    
    # API Settings
    CORS_ORIGINS: str = "*"  # Separar por comas si son múltiples
    MAX_TOP_K: int = 50
    DEFAULT_TOP_K: int = 10
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Singleton para obtener settings.
    @lru_cache asegura que se cree una sola instancia.
    """
    return Settings()
