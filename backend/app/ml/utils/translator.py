from typing import Optional, Dict, Any
from app.core.utils import get_logger

logger = get_logger(__name__)


class Translator:
    def __init__(self):
        self._translation_models = {}
        self._initialized = False
        
    def _initialize_translator(self):
        if self._initialized:
            return
        
        try:
            import argostranslate.package
            import argostranslate.translate
            
            logger.info("Initializing Argos Translate for offline translation")
            
            installed_languages = argostranslate.translate.get_installed_languages()
            logger.info(f"Installed translation languages: {[str(lang) for lang in installed_languages]}")
            
            self._installed_languages = {str(lang): lang for lang in installed_languages}
            self._initialized = True
            logger.info("Argos Translate initialized successfully")
            
        except ImportError:
            logger.warning("Argos Translate not available. Using fallback translation.")
            self._initialized = False
        except Exception as e:
            logger.warning(f"Failed to initialize Argos Translate: {str(e)}. Using fallback.")
            self._initialized = False
    
    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if not text or not text.strip():
            return text
        
        if source_lang == target_lang:
            return text
        
        self._initialize_translator()
        
        if not self._initialized:
            return self._fallback_translate(text, source_lang, target_lang)
        
        try:
            import argostranslate.translate
            
            source_code = self._normalize_lang_code(source_lang)
            target_code = self._normalize_lang_code(target_lang)
            
            if source_code not in self._installed_languages or target_code not in self._installed_languages:
                logger.warning(f"Translation pair not available: {source_code} -> {target_code}")
                return self._fallback_translate(text, source_lang, target_lang)
            
            translated = argostranslate.translate.translate(
                text,
                self._installed_languages[source_code],
                self._installed_languages[target_code]
            )
            
            logger.debug(f"Translated: {source_code} -> {target_code}")
            return translated
            
        except Exception as e:
            logger.warning(f"Translation failed: {str(e)}. Using fallback.")
            return self._fallback_translate(text, source_lang, target_lang)
    
    def _normalize_lang_code(self, lang: str) -> str:
        lang_map = {
            "ur": "ur",
            "ur_roman": "ur",
            "hi": "hi",
            "en": "en",
            "ar": "ar"
        }
        return lang_map.get(lang.lower(), "en")
    
    def _fallback_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        if source_lang == target_lang:
            return text
        
        logger.debug(f"Using fallback translation (no-op): {source_lang} -> {target_lang}")
        return text
    
    def is_translation_available(self, source_lang: str, target_lang: str) -> bool:
        if source_lang == target_lang:
            return True
        
        self._initialize_translator()
        
        if not self._initialized:
            return False
        
        source_code = self._normalize_lang_code(source_lang)
        target_code = self._normalize_lang_code(target_lang)
        
        return (
            source_code in self._installed_languages and
            target_code in self._installed_languages
        )


_translator_instance: Optional[Translator] = None


def get_translator() -> Translator:
    global _translator_instance
    if _translator_instance is None:
        _translator_instance = Translator()
    return _translator_instance

