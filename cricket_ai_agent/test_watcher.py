import sys
import os
import time

# Add src to the path so we can import modules
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from watcher.watcher import MatchWatcher
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()

# Setup Logger
logger = setup_logger("TestWatcherModule")

# Mock the API Client so we don't actually hit an external service
class MockRapidAPIClient:
    def __init__(self, *args, **kwargs):
        self.poll_count = 0
        
    def fetch_data(self, endpoint_url: str, *args, **kwargs):
        self.poll_count += 1
        
        # Poll 1: Initial Game State
        if self.poll_count == 1:
            logger.info("Mock API: Returning Ball 1 data.", extra={"event_type": "MOCK_API_CALL"})
            return {"match_id": 123, "ball_number": 1.1, "score": 1, "striker": "Player A"}
            
        # Poll 2: No new ball yet
        elif self.poll_count == 2:
            logger.info("Mock API: Returning identical data.", extra={"event_type": "MOCK_API_CALL"})
            return {"match_id": 123, "ball_number": 1.1, "score": 1, "striker": "Player A"}
            
        # Poll 3: New Ball!
        elif self.poll_count == 3:
            logger.info("Mock API: Returning Ball 2 data.", extra={"event_type": "MOCK_API_CALL"})
            return {"match_id": 123, "ball_number": 1.2, "score": 2, "striker": "Player B"}
            
        else:
            return None # Simulate nothing

def test_watcher():
    watcher = MatchWatcher(CONFIG, logger)
    
    # Inject Mock Client
    watcher.client = MockRapidAPIClient()
    
    print("--- Starting Detailed Watcher Test ---")
    
    # Manually step through the loop logic instead of blocking on start()
    watcher.is_running = True
    
    for _ in range(3):
        logger.info("Initiating API poll...", extra={"event_type": "API_POLL_START"})
        
        # Fetch data (from mock)
        match_data = watcher.client.fetch_data(watcher.endpoint_url)
        
        # Process data
        if match_data:
            watcher.process_match_data(match_data)
        
        print("-" * 50)
        time.sleep(1) # wait a little bit
        
    print("--- Detailed Watcher Test Complete ---")
    
    # Check if file exists
    output_path = watcher.output_file
    if os.path.exists(output_path):
        print(f"Success! {output_path} exists.")
        try:
            with open(output_path, 'r') as f:
                content = f.read()
                print(f"File Contents:\n{content}")
        except Exception as e:
            print(f"Error reading file: {e}")
            
    else:
        print(f"Error: {output_path} was not created.")

if __name__ == "__main__":
    test_watcher()
