import sys
import os

# Add src to the path so we can import utils
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger, log_event

def main():
    logger = setup_logger("TestLoggerModule")
    
    # Standard log
    logger.info("This is a standard log message without a specific event type.")
    
    # Log with event type
    logger.info("This is an info message with an event type.", extra={"event_type": "TEST_EVENT"})
    
    # Using the helper function
    log_event(logger, "CRITICAL_EVENT", "This is a critical system event.")
    
    print("Logs have been written to console and file.")

if __name__ == "__main__":
    main()
