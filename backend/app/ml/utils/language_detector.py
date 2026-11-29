from typing import Optional, Dict, Any
import re
from app.core.utils import get_logger

logger = get_logger(__name__)


class LanguageDetector:
    def __init__(self):
        self.urdu_pattern = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]')
        self.hindi_pattern = re.compile(r'[\u0900-\u097F]')
        self.arabic_pattern = re.compile(r'[\u0600-\u06FF]')
        
    def detect(self, text: str) -> str:
        if not text or not text.strip():
            return "en"
        
        text_lower = text.lower().strip()
        
        urdu_chars = len(self.urdu_pattern.findall(text))
        hindi_chars = len(self.hindi_pattern.findall(text))
        arabic_chars = len(self.arabic_pattern.findall(text))
        total_chars = len(text.replace(' ', ''))
        
        if total_chars == 0:
            return "en"
        
        urdu_ratio = urdu_chars / total_chars if total_chars > 0 else 0
        hindi_ratio = hindi_chars / total_chars if total_chars > 0 else 0
        arabic_ratio = arabic_chars / total_chars if total_chars > 0 else 0
        
        if urdu_ratio > 0.1:
            return "ur"
        elif hindi_ratio > 0.1:
            return "hi"
        elif arabic_ratio > 0.1:
            return "ar"
        
        roman_urdu_indicators = [
            'ka', 'ki', 'ke', 'ko', 'se', 'me', 'ne', 'ho', 'hai', 'hain',
            'tha', 'thi', 'the', 'kya', 'kyun', 'kab', 'kahan', 'kaise'
        ]
        
        words = text_lower.split()
        roman_urdu_count = sum(1 for word in words if word in roman_urdu_indicators)
        
        if len(words) > 0 and roman_urdu_count / len(words) > 0.15:
            return "ur_roman"
        
        return "en"
    
    def normalize_language(self, lang: str) -> str:
        lang_map = {
            "ur_roman": "ur",
            "urdu": "ur",
            "hindi": "hi",
            "arabic": "ar",
            "english": "en",
            "en": "en",
            "ur": "ur",
            "hi": "hi",
            "ar": "ar"
        }
        return lang_map.get(lang.lower(), "en")


_language_detector_instance: Optional[LanguageDetector] = None


def get_language_detector() -> LanguageDetector:
    global _language_detector_instance
    if _language_detector_instance is None:
        _language_detector_instance = LanguageDetector()
    return _language_detector_instance

