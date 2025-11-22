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


def _normalize_repetitions(text: str) -> str:

    if not text:
        return text

    s = text

    s = re.sub(r'([!?؟])\1{2,}', r'\1\1', s)
    s = re.sub(r'(\.)\1{2,}', '...', s)

    s = re.sub(r'([A-Za-z\u0600-\u06FF\u0900-\u097F])\1{2,}', r'\1\1', s)

    for n in (2, 3):
        pattern = re.compile(r'(([A-Za-z\u0600-\u06FF\u0900-\u097F]{' + str(n) + r'}))\1{3,}', flags=re.IGNORECASE)
        s = pattern.sub(r'\1\1', s)

    s = re.sub(r'\b(\w+)(?:\s+\1){2,}\b', r'\1', s, flags=re.IGNORECASE)
    

    for phrase_len in range(4, 1, -1):

        phrase_pattern = r'\w+'
        for _ in range(phrase_len - 1):
            phrase_pattern += r'\s+\w+'
        

        full_pattern = r'\b(' + phrase_pattern + r')(?:\s+\1){2,}\b'
        s = re.sub(full_pattern, r'\1', s, flags=re.IGNORECASE)
    

    words = s.split()
    if len(words) >= 6:  
        result_words = []
        i = 0
        
        while i < len(words):
            found_repetition = False
            
            # Check for phrase repetitions of length 2-4 words
            for phrase_len in range(4, 1, -1):
                if i + (phrase_len * 3) > len(words):
                    continue
                
                # Get the potential phrase
                phrase = words[i:i+phrase_len]
                phrase_lower = ' '.join(phrase).lower()
                
                # Count how many times this phrase repeats consecutively
                repeat_count = 1
                next_pos = i + phrase_len
                
                while next_pos + phrase_len <= len(words):
                    next_phrase = words[next_pos:next_pos+phrase_len]
                    next_phrase_lower = ' '.join(next_phrase).lower()
                    
                    if next_phrase_lower == phrase_lower:
                        repeat_count += 1
                        next_pos += phrase_len
                    else:
                        break
                
                # If phrase repeats 3+ times consecutively, keep only one instance
                if repeat_count >= 3:
                    result_words.extend(phrase)
                    i = next_pos
                    found_repetition = True
                    break
            
            if not found_repetition:
                result_words.append(words[i])
                i += 1
        
        s = ' '.join(result_words)

    return s


def detect_roman_urdu(text: str) -> bool:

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
    collapse_repetitions: bool = True,
) -> str:
 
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

    if collapse_repetitions:
        cleaned = _normalize_repetitions(cleaned)
    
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

    if 'text' in chunk:
        original_text = chunk['text']
        cleaned_text = clean_text(original_text, language=language)
        chunk['text'] = cleaned_text
        chunk['text_length'] = len(cleaned_text)
        chunk['original_text_length'] = len(original_text)
    
    return chunk


def clean_chunks(chunks: List[dict], language: Optional[str] = None) -> List[dict]:

    cleaned_chunks = []
    for chunk in chunks:
        cleaned_chunk = clean_chunk_text(chunk.copy(), language=language)
        cleaned_chunks.append(cleaned_chunk)
    
    return cleaned_chunks

