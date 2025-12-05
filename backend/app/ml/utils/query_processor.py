from typing import Dict, Any, Optional
from app.ml.utils.language_detector import get_language_detector
from app.ml.utils.translator import get_translator
from app.core.utils import get_logger

logger = get_logger(__name__)


class QueryProcessor:
    def __init__(self):
        self.language_detector = get_language_detector()
        self.translator = get_translator()
    
    def process_query(
        self,
        query: str,
        transcript_language: Optional[str] = None
    ) -> Dict[str, Any]:
        if not query or not query.strip():
            return {
                "original_query": query,
                "processed_query": query,
                "query_language": "en",
                "transcript_language": transcript_language or "en",
                "translated": False,
                "translation_used": False
            }
        
        query_lang = self.language_detector.detect(query)
        query_lang_normalized = self.language_detector.normalize_language(query_lang)
        
        transcript_lang_normalized = transcript_language or "en"
        if transcript_language:
            transcript_lang_normalized = self.language_detector.normalize_language(transcript_language)
        
        processed_query = query
        translation_used = False
        
        if query_lang_normalized != transcript_lang_normalized:
            # Special handling for Roman Urdu
            # If transcript is Roman Urdu (normalized to 'ur' usually, but we need to be careful)
            # If we detected "Roman Urdu" specifically in the caller, we should respect that.
            
            # Check if we should skip translation for Roman Urdu
            skip_translation = False
            if transcript_language == "Roman Urdu" and query_lang_normalized == "en":
                logger.info("Skipping translation for English query on Roman Urdu transcript")
                skip_translation = True
            
            if not skip_translation:
                logger.info(
                    f"Query language ({query_lang_normalized}) differs from transcript language "
                    f"({transcript_lang_normalized}). Translating query..."
                )
                
                try:
                    translated = self.translator.translate(
                        query,
                        source_lang=query_lang_normalized,
                        target_lang=transcript_lang_normalized
                    )
                    
                    if translated and translated != query:
                        processed_query = translated
                        translation_used = True
                        logger.info(
                            f"Query translated: '{query[:50]}...' -> '{translated[:50]}...' "
                            f"({query_lang_normalized} -> {transcript_lang_normalized})"
                        )
                    else:
                        logger.warning("Translation returned same text, using original query")
                        
                except Exception as e:
                    logger.warning(f"Translation failed: {str(e)}. Using original query.")
                    processed_query = query
        
        return {
            "original_query": query,
            "processed_query": processed_query,
            "query_language": query_lang_normalized,
            "transcript_language": transcript_lang_normalized,
            "translated": translation_used,
            "translation_used": translation_used
        }
    
    def translate_answer(
        self,
        answer: str,
        source_language: str,
        target_language: str
    ) -> str:
        if not answer or source_language == target_language:
            return answer
        
        try:
            translated = self.translator.translate(
                answer,
                source_lang=source_language,
                target_lang=target_language
            )
            
            if translated and translated != answer:
                logger.debug(f"Answer translated: {source_language} -> {target_language}")
                return translated
            
            return answer
            
        except Exception as e:
            logger.warning(f"Answer translation failed: {str(e)}")
            return answer


_query_processor_instance: Optional[QueryProcessor] = None


def get_query_processor() -> QueryProcessor:
    global _query_processor_instance
    if _query_processor_instance is None:
        _query_processor_instance = QueryProcessor()
    return _query_processor_instance

