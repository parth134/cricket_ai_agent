import logging
import uuid
import yaml
import os
from datetime import datetime

# Load configuration (with fallback defaults)
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {
            "logging": {
                "level": "INFO",
                "log_dir": "logs"
            }
        }

CONFIG = load_config()

class CricketFormatter(logging.Formatter):
    """Custom formatter to enforce structured logging format."""
    def __init__(self, run_id):
        super().__init__()
        self.run_id = run_id

    def format(self, record):
        # Allow passing event_type via extra
        event_type = getattr(record, 'event_type', 'GENERAL_LOG')
        # Structure: timestamp | module_name | event_type | status | message
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S,%f")[:-3]
        module_name = record.name
        status = record.levelname
        message = record.getMessage()

        # We also prepend the run_id for full traceability
        return f"{timestamp} | {self.run_id} | {module_name} | {event_type} | {status} | {message}"


def setup_logger(module_name: str) -> logging.Logger:
    """Sets up a logger with a unique run ID for the session."""
    
    # We maintain a single run_id per process execution
    if not hasattr(setup_logger, "run_id"):
        setup_logger.run_id = str(uuid.uuid4())[:8]

    logger = logging.getLogger(module_name)
    
    # Only configure if handlers aren't set to avoid duplication
    if not logger.handlers:
        log_config = CONFIG.get("logging", {})
        log_level_str = log_config.get("level", "INFO").upper()
        log_dir = log_config.get("log_dir", "logs")
        
        # Ensure log directory exists
        os.makedirs(log_dir, exist_ok=True)
        
        # Setting root level
        log_level = getattr(logging, log_level_str, logging.INFO)
        logger.setLevel(log_level)
        
        # Generate log filename dynamically
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_dir, f"pipeline_{timestamp_str}.log")

        # Custom Formatter
        formatter = CricketFormatter(setup_logger.run_id)

        # File Handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # Console Handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # Prevent propagation to the root logger to avoid duplicate logs if root is also configured
        logger.propagate = False

    return logger

# Example utility function for standardizing event logging
def log_event(logger: logging.Logger, event_type: str, message: str, level: int = logging.INFO):
    """Helper to ensure event_type is passed consistently."""
    logger.log(level, message, extra={'event_type': event_type})
