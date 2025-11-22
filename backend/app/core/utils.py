import logging
import sys
from pathlib import Path
from typing import Optional
from app.core.config import get_settings

_settings = None
_logger: Optional[logging.Logger] = None

def get_logger(name: Optional[str] = None) -> logging.Logger:
    global _logger

    if _logger is None:
        settings = get_settings()
        logger_name = name or __name__
        logger = logging.getLogger(logger_name)
        log_level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
        logger.setLevel(log_level)

        if logger.handlers:
            return logger

        class UnicodeStreamHandler(logging.StreamHandler):
            def emit(self, record):
                try:
                    msg = self.format(record)
                    stream = self.stream
                    try:
                        stream.write(msg + self.terminator)
                    except UnicodeEncodeError:
                        safe_msg = msg.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8', errors='replace')
                        stream.write(safe_msg + self.terminator)
                    self.flush()
                except Exception:
                    self.handleError(record)
        
        console_handler = UnicodeStreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        logger.propagate = False
        _logger = logger

    return _logger
