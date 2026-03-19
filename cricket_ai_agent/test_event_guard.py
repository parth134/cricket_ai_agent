import sys
import os
import time

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from event_guard.guard import EventGuard
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()

# Override config window to a tiny value to test expiration
CONFIG["event_guard"] = {"time_window_seconds": 2}

logger = setup_logger("TestEventGuardModule")

def test_event_guard():
    guard = EventGuard(CONFIG, logger)
    
    print("--- Starting Detailed Event Guard Test ---")
    
    event_1 = {
        "event_type": "run_rate_pressure",
        "match_state": {"overs": 1.1, "score": 5}  # Hash: run_rate_pressure_1.1_5
    }
    
    event_2 = {
        "event_type": "run_rate_pressure",
        "match_state": {"overs": 1.1, "score": 5} # Identical Context -> Duplicate
    }
    
    event_3 = {
        "event_type": "run_rate_pressure",
        "match_state": {"overs": 1.2, "score": 6} # Different Context -> Valid New Event
    }
    
    # 1. First time seeing event 1
    print("\nProcessing Initial Event...")
    result_1 = guard.should_process(event_1)
    print(f"Should Process Event 1? {result_1} (Expected: True)")
    
    # 2. Immediate duplicate
    print("\nProcessing Duplicate Event...")
    result_2 = guard.should_process(event_2)
    print(f"Should Process Event 2? {result_2} (Expected: False)")
    
    # 3. New context event
    print("\nProcessing New Context Event...")
    result_3 = guard.should_process(event_3)
    print(f"Should Process Event 3? {result_3} (Expected: True)")
    
    # 4. Wait for expiration window
    print("\nWaiting 3 seconds for Time Window to Expire...")
    time.sleep(3)
    
    # 5. Send identical context again
    print("\nProcessing Identical Event after Expiration...")
    result_4 = guard.should_process(event_1)
    print(f"Should Process Event 4? {result_4} (Expected: True)")
    
    print("\n--- Detailed Event Guard Test Complete ---")

if __name__ == "__main__":
    test_event_guard()
