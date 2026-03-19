import sys
import os

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from event_detector.detector import EventDetector
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()
logger = setup_logger("TestEventDetectorModule")

def test_event_detector():
    detector = EventDetector(CONFIG, logger)
    
    print("--- Starting Detailed Event Detector Test ---")
    
    # 1. Test Boundary Surge (Batting Acceleration)
    print("\nTesting Batting Acceleration (3 boundaries in an over)...")
    match_state_1 = {"overs": 1.1, "score": 4, "partnership_runs": 4}
    events = detector.detect_events(match_state_1, {"runs": 4, "is_boundary": True})
    
    match_state_2 = {"overs": 1.2, "score": 8, "partnership_runs": 8}
    events = detector.detect_events(match_state_2, {"runs": 4, "is_boundary": True})
    
    match_state_3 = {"overs": 1.3, "score": 12, "partnership_runs": 12}
    events = detector.detect_events(match_state_3, {"runs": 4, "is_boundary": True})
    for e in events:
        if e['event_type'] == 'batting_acceleration': print("SUCCESS: batting_acceleration detected")
        
    # 2. Test Middle Order Collapse
    print("\nTesting Middle Order Collapse (2 wickets in 3 overs)...")
    # Wicket 1 at 3.1
    match_state = {"overs": 3.1, "score": 20, "partnership_runs": 0}
    detector.detect_events(match_state, {"runs": 0, "is_wicket": True})
    
    # Wicket 2 at 4.5 (Difference is 1.4 overs, <= 3.0)
    match_state = {"overs": 4.5, "score": 30, "partnership_runs": 0}
    events = detector.detect_events(match_state, {"runs": 0, "is_wicket": True})
    for e in events:
        if e['event_type'] == 'middle_order_collapse': print("SUCCESS: middle_order_collapse detected")
    
    # 3. Test Bowling Pressure (10 dot balls)
    print("\nTesting Bowling Pressure (10 consecutive dots)...")
    detector.consecutive_dot_balls = 9 # Fast forward
    match_state = {"overs": 5.4, "score": 30}
    events = detector.detect_events(match_state, {"runs": 0})
    for e in events:
         if e['event_type'] == 'bowling_pressure': print("SUCCESS: bowling_pressure detected")
         
    # 4. Test Partnership Milestone
    print("\nTesting Partnership Milestone...")
    match_state = {"overs": 7.0, "score": 80, "partnership_runs": 51}
    events = detector.detect_events(match_state, {"runs": 1})
    for e in events:
         if e['event_type'] == 'partnership_building': print("SUCCESS: partnership_building detected")
         
    # 5. Phase events
    print("\nTesting Phase Events...")
    match_state = {"overs": 6.0, "score": 50}
    events = detector.detect_events(match_state, {"runs": 1})
    for e in events:
         if e['event_type'] == 'powerplay_complete': print("SUCCESS: powerplay_complete detected")
         
    match_state = {"overs": 16.0, "score": 150}
    events = detector.detect_events(match_state, {"runs": 1})
    for e in events:
         if e['event_type'] == 'death_overs_phase': print("SUCCESS: death_overs_phase detected")
    
    print("\n--- Detailed Event Detector Test Complete ---")

if __name__ == "__main__":
    test_event_detector()
