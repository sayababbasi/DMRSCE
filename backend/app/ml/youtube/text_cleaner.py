import re
from typing import List, Optional
from app.core.utils import get_logger

logger = get_logger()

FILLER_WORDS = {
    "en": ["um", "uh", "er", "ah", "eh", "hmm", "like", "you know", "actually", "basically", "literally"],
    "hi": ["अरे", "अच्छा", "तो", "वो", "यानी", "मतलब", "जैसे", "वैसे"],
    "ur": ["یعنی", "تو", "وہ", "ارے", "اچھا", "مطلب"],
    # Roman Urdu filler words
    "ur-Latn": ["yani", "to", "woh", "arey", "achha", "matlab", "jaise", "waise", "bas", "ab", "phir"],
}

# Roman Urdu patterns - common words written in English script
ROMAN_URDU_PATTERNS = {
    "main": "میں", "tum": "تم", "aap": "آپ", "woh": "وہ", "yeh": "یہ",
    "kya": "کیا", "kaise": "کیسے", "kab": "کب", "kahan": "کہاں", "kyun": "کیوں",
    "achha": "اچھا", "theek": "ٹھیک", "bilkul": "بالکل", "zaroor": "ضرور",
    "matlab": "مطلب", "yani": "یعنی", "phir": "پھر", "ab": "اب",
    "hai": "ہے", "hain": "ہیں", "tha": "تھا", "thi": "تھی", "the": "تھے",
    "ho": "ہو", "hoon": "ہوں", "hoga": "ہوگا", "hogi": "ہوگی",
    "nahi": "نہیں", "na": "نا", "haan": "ہاں", "ji": "جی",
    "aur": "اور", "lekin": "لیکن", "magar": "مگر", "par": "پر",
    "se": "سے", "ko": "کو", "ka": "کا", "ki": "کی", "ke": "کے",
    "mein": "میں", "par": "پر", "tak": "تک", "se": "سے",
}

TIMESTAMP_PATTERNS = [
    r'\d{1,2}:\d{2}:\d{2}',  # HH:MM:SS
    r'\d{1,2}:\d{2}',  # MM:SS
    r'\[\d{1,2}:\d{2}:\d{2}\]',  # [HH:MM:SS]
    r'\[\d{1,2}:\d{2}\]',  # [MM:SS]
    r'\(\d{1,2}:\d{2}:\d{2}\)',  # (HH:MM:SS)
    r'\(\d{1,2}:\d{2}\)',  # (MM:SS)
]

NON_SPEECH_PATTERNS = [
    r'\[.*?\]',  # [music], [laughter], etc.
    r'\(.*?\)',  # (applause), (noise), etc.
    r'<.*?>',  # <music>, <noise>, etc.
]


def detect_roman_urdu(text: str) -> bool:
    """
    Detect if text contains Roman Urdu (Urdu written in English script).
    
    Args:
        text: Input text to check
        
    Returns:
        True if text appears to be Roman Urdu
    """
    if not text:
        return False
    
    text_lower = text.lower()
    # Check for common Roman Urdu words
    roman_urdu_words = list(ROMAN_URDU_PATTERNS.keys())
    found_count = sum(1 for word in roman_urdu_words if word in text_lower)
    
    # If more than 2 Roman Urdu words found, likely Roman Urdu
    return found_count >= 2


def clean_text(
    text: str,
    language: Optional[str] = None,
    remove_fillers: bool = True,
    remove_timestamps: bool = True,
    remove_non_speech: bool = True,
    normalize_whitespace: bool = True,
    normalize_case: bool = False,
    enable_roman_urdu_detection: bool = True,
) -> str:
    """
    Clean transcript text by removing noise, filler words, timestamps, and normalizing.
    
    Args:
        text: Input text to clean
        language: Language code (en, hi, ur) for filler word removal
        remove_fillers: Whether to remove filler words
        remove_timestamps: Whether to remove timestamp patterns
        remove_non_speech: Whether to remove non-speech markers
        normalize_whitespace: Whether to normalize whitespace
        normalize_case: Whether to convert to lowercase (default: False to preserve proper nouns)
        
    Returns:
        Cleaned text string
    """
    if not text or not text.strip():
        return ""
    
    cleaned = text.strip()
    
    # Detect Roman Urdu if enabled
    if enable_roman_urdu_detection and language != "ur-Latn":
        if detect_roman_urdu(cleaned):
            language = "ur-Latn"  # Override language to Roman Urdu
            logger.debug("Detected Roman Urdu text")
    
    if remove_non_speech:
        for pattern in NON_SPEECH_PATTERNS:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
    
    if remove_timestamps:
        for pattern in TIMESTAMP_PATTERNS:
            cleaned = re.sub(pattern, '', cleaned)
    
    if remove_fillers and language:
        fillers = FILLER_WORDS.get(language, [])
        if fillers:
            filler_pattern = r'\b(' + '|'.join(re.escape(f) for f in fillers) + r')\b'
            cleaned = re.sub(filler_pattern, '', cleaned, flags=re.IGNORECASE)
    
    if normalize_whitespace:
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = cleaned.strip()
    
    if normalize_case:
        cleaned = cleaned.lower()
    
    return cleaned


def clean_chunk_text(chunk: dict, language: Optional[str] = None) -> dict:
    """
    Clean text in a transcript chunk dictionary.
    
    Args:
        chunk: Chunk dictionary with 'text' key
        language: Language code for filler word removal
        
    Returns:
        Chunk dictionary with cleaned text
    """
    if 'text' in chunk:
        original_text = chunk['text']
        cleaned_text = clean_text(original_text, language=language)
        chunk['text'] = cleaned_text
        chunk['text_length'] = len(cleaned_text)
        chunk['original_text_length'] = len(original_text)
    
    return chunk


def clean_chunks(chunks: List[dict], language: Optional[str] = None) -> List[dict]:
    """
    Clean text in multiple transcript chunks.
    
    Args:
        chunks: List of chunk dictionaries
        language: Language code for filler word removal
        
    Returns:
        List of chunks with cleaned text
    """
    cleaned_chunks = []
    for chunk in chunks:
        cleaned_chunk = clean_chunk_text(chunk.copy(), language=language)
        cleaned_chunks.append(cleaned_chunk)
    
    return cleaned_chunks

