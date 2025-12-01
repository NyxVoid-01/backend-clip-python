"""
Servicio CLIP - Manejo del modelo de IA
"""
import torch
import clip
from typing import List, Optional
from PIL import Image
import io
from app.config import get_settings

settings = get_settings()


class CLIPService:
    """
    Servicio singleton para manejar el modelo CLIP.
    Carga el modelo una sola vez y lo reutiliza.
    """
    
    _instance: Optional['CLIPService'] = None
    _model = None
    _preprocess = None
    _device = None
    _model_name = None
    
    def __new__(cls):
        """Patrón Singleton - solo una instancia"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_model(self) -> None:
        """
        Carga el modelo CLIP en memoria.
        Se ejecuta una sola vez al iniciar la aplicación.
        """
        if self._model is not None:
            print("⚠️  Modelo CLIP ya está cargado")
            return
        
        try:
            print(f"🔄 Cargando modelo CLIP: {settings.MODEL_NAME}...")
            
            # Detectar device
            self._device = settings.DEVICE
            if self._device == "cuda" and not torch.cuda.is_available():
                print("⚠️  CUDA no disponible, usando CPU")
                self._device = "cpu"
            
            # Cargar modelo
            self._model, self._preprocess = clip.load(
                settings.MODEL_NAME,
                device=self._device
            )
            self._model_name = settings.MODEL_NAME
            
            # Poner en modo evaluación (no training)
            self._model.eval()
            
            print(f"✅ Modelo CLIP cargado en {self._device}")
            
        except Exception as e:
            print(f"❌ Error al cargar modelo CLIP: {e}")
            raise
    
    def is_loaded(self) -> bool:
        """Verificar si el modelo está cargado"""
        return self._model is not None
    
    def get_model_name(self) -> str:
        """Obtener nombre del modelo"""
        return self._model_name or "No cargado"
    
    def encode_text(self, query: str) -> List[float]:
        """
        Convierte texto a embedding vectorial.
        
        Args:
            query: Texto de búsqueda
            
        Returns:
            Lista de 512 floats normalizados
            
        Raises:
            RuntimeError: Si el modelo no está cargado
        """
        if not self.is_loaded():
            raise RuntimeError("Modelo CLIP no está cargado")
        
        try:
            # Tokenizar texto
            text_tokens = clip.tokenize([query]).to(self._device)
            
            # Generar embedding (sin calcular gradientes)
            with torch.no_grad():
                text_features = self._model.encode_text(text_tokens)
                
                # Normalizar (L2 norm)
                text_features = text_features / text_features.norm(dim=-1, keepdim=True)
                
                # Convertir a numpy y luego a lista
                embedding = text_features.cpu().numpy()[0].tolist()
            
            return embedding
            
        except Exception as e:
            print(f"❌ Error al generar embedding: {e}")
            raise
    
    def encode_image(self, image_bytes: bytes) -> List[float]:
        """
        Convierte imagen a embedding vectorial.
        
        Args:
            image_bytes: Bytes de la imagen (JPEG, PNG, etc.)
            
        Returns:
            Lista de 512 floats normalizados
            
        Raises:
            RuntimeError: Si el modelo no está cargado
            ValueError: Si la imagen no es válida
        """
        if not self.is_loaded():
            raise RuntimeError("Modelo CLIP no está cargado")
        
        try:
            # Convertir bytes a PIL.Image
            image = Image.open(io.BytesIO(image_bytes))
            
            # Convertir a RGB si es necesario (por si es PNG con alpha o escala de grises)
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Preprocesar imagen (resize, normalize, etc.)
            image_input = self._preprocess(image).unsqueeze(0).to(self._device)
            
            # Generar embedding (sin calcular gradientes)
            with torch.no_grad():
                image_features = self._model.encode_image(image_input)
                
                # Normalizar (L2 norm)
                image_features = image_features / image_features.norm(dim=-1, keepdim=True)
                
                # Convertir a numpy y luego a lista
                embedding = image_features.cpu().numpy()[0].tolist()
            
            return embedding
            
        except Exception as e:
            print(f"❌ Error al procesar imagen: {e}")
            raise ValueError(f"Error al procesar imagen: {str(e)}")
    
    def unload_model(self) -> None:
        """Liberar memoria del modelo"""
        if self._model is not None:
            del self._model
            del self._preprocess
            self._model = None
            self._preprocess = None
            
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            print("🗑️  Modelo CLIP descargado de memoria")


# Instancia global del servicio
clip_service = CLIPService()
