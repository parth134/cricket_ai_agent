import sys
import os
import json

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from state_engine.state import MatchStateEngine
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()
logger = setup_logger("TestStateEngineModule")

def test_state_engine():
    engine = MatchStateEngine(CONFIG, logger)
    
    # Set a target for RRR
    engine.state["target"] = 160
    
    print("--- Starting Detailed State Engine Test ---")
    
    deliveries = [
        {"runs": 0, "is_wicket": False, "is_boundary": False, "desc": "Dot ball"},
        {"runs": 1, "is_wicket": False, "is_boundary": False, "desc": "Single"},
        {"runs": 4, "is_wicket": False, "is_boundary": True, "desc": "Boundary four"},
        {"runs": 3, "is_wicket": False, "is_boundary": False, "desc": "Triple"},
        {"runs": 1, "is_wicket": False, "is_boundary": False, "desc": "Single"},
        {"runs": 6, "is_wicket": False, "is_boundary": True, "desc": "Six!"}, # Ends over 1
    ]
    
    for i, ball in enumerate(deliveries):
        print(f"Processing delivery {i+1}: {ball['desc']}")
        engine.process_delivery(ball)
        print("-" * 30)
        
    print("--- Detailed State Engine Test Complete ---")
    
    # Verify State File
    output_path = engine.state_file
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
    test_state_engine()
