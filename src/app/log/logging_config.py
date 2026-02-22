import logging
import sys

class MaskingFilter(logging.Filter):
    def filter(self, record):
        msg = str(record.msg)
        # Very simple masking for now (Vấp ngã 2)
        if "key" in msg.lower() or "secret" in msg.lower():
            record.msg = "[REDACTED]"
        return True

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Add masking filter
    for handler in logging.root.handlers:
        handler.addFilter(MaskingFilter())
        
    logging.info("Logging initialized")
    
    # Silence noisy logs (Vấp ngã 4)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("elasticsearch").setLevel(logging.WARNING)
