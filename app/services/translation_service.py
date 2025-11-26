"""
Servicio de Traducción - Convierte español a inglés
"""
from googletrans import Translator
import re


class TranslationService:
    """
    Servicio para traducir queries del español al inglés.
    CLIP funciona mejor con inglés.
    """
    
    def __init__(self):
        self.translator = Translator()
    
    def is_spanish(self, text: str) -> bool:
        """
        Detecta si el texto contiene palabras en español.
        
        Args:
            text: Texto a verificar
            
        Returns:
            True si detecta español, False si no
        """
        # Palabras comunes en español que no existen en inglés
        spanish_indicators = [
            'perro', 'gato', 'avión', 'avion', 'coche', 'auto',
            'corriendo', 'volando', 'rojo', 'azul', 'verde',
            'negro', 'blanco', 'grande', 'pequeño', 'casa',
            'árbol', 'arbol', 'niño', 'niña', 'hombre', 'mujer',
            'comiendo', 'durmiendo', 'jugando', 'saltando'
        ]
        
        text_lower = text.lower()
        
        # Si contiene tildes, es español
        if re.search(r'[áéíóúñü]', text_lower):
            return True
        
        # Si contiene palabras en español
        words = text_lower.split()
        for word in words:
            if word in spanish_indicators:
                return True
        
        return False
    
    def translate_to_english(self, text: str) -> str:
        """
        Traduce texto del español al inglés.
        
        Args:
            text: Texto en español
            
        Returns:
            Texto traducido al inglés
        """
        try:
            # Si no es español, retornar como está
            if not self.is_spanish(text):
                return text
            
            # Traducir
            translation = self.translator.translate(text, src='es', dest='en')
            translated_text = translation.text
            
            print(f"🌐 Traducción: '{text}' → '{translated_text}'")
            
            return translated_text
            
        except Exception as e:
            print(f"⚠️ Error al traducir, usando texto original: {e}")
            return text


# Instancia global del servicio
translation_service = TranslationService()
