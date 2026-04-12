import logging
import sys
import io

# Force UTF-8 for standard streams on Windows to handle Vietnamese/Unicode characters
if sys.platform.startswith('win'):
    if hasattr(sys.stdout, 'buffer'):
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Icons for different log levels and events
IS_WINDOWS = sys.platform.startswith('win')

if IS_WINDOWS:
    # Windows fallback icons
    ICONS = {
        'DEBUG': '[D]',
        'INFO': '[I]',
        'WARNING': '[W]',
        'ERROR': '[E]',
        'CRITICAL': '[C]',
        'SEARCH': '[S]',
        'EMERGENCY': '[!!]'
    }
else:
    # Emoji icons for modern terminals
    ICONS = {
        'DEBUG': '🔍',
        'INFO': '💡',
        'WARNING': '⚠️',
        'ERROR': '❌',
        'CRITICAL': '🚨',
        'SEARCH': '🔎',
        'EMERGENCY': '🚑'
    }

class IconFormatter(logging.Formatter):
    """
    Custom formatter that adds icons based on log level or event type.
    """
    def format(self, record):
        icon = ICONS.get(record.levelname, '')
        
        # Support for custom event types passed via 'extra'
        if hasattr(record, 'event_type'):
            icon = ICONS.get(record.event_type.upper(), icon)
            
        record.icon = icon
        return super().format(record)

def setup_enhanced_logging(level=logging.INFO):
    """
    Configure the root logger with the IconFormatter.
    """
    logger = logging.getLogger()
    logger.setLevel(level)
    
    # Use stdout for logs
    handler = logging.StreamHandler(sys.stdout)
    
    # Format with icon
    log_format = '%(icon)s %(asctime)s [%(levelname)s] %(name)s: %(message)s'
    formatter = IconFormatter(log_format, datefmt='%H:%M:%S')
    handler.setFormatter(formatter)
    
    # Replace existing handlers
    logger.handlers = [handler]
    
    return logger
