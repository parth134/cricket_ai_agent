import sys
import os
import json

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from parser_ai.parser import MatchParser
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()
logger = setup_logger("TestParserAIModule")

def test_parser():
    parser = MatchParser(CONFIG, logger)
    
    print("\n--- Starting Parser AI Test ---")
    
    # =========================================================
    # Test 1: Parse a realistic Cricbuzz-style API response
    # =========================================================
    print("\n[Test 1] Parsing a Cricbuzz-style raw API payload...")
    raw_cricbuzz_data = {
        "matchHeader": {
            "matchId": 91515,
            "matchDescription": "3rd T20I",
            "matchFormat": "T20",
            "team1": {"name": "India"},
            "team2": {"name": "Australia"}
        },
        "miniscore": {
            "inningsId": 1,
            "batsmanStriker": {
                "batName": "Virat Kohli",
                "batRuns": 45,
                "batBalls": 30
            },
            "batsmanNonStriker": {
                "batName": "Rohit Sharma",
                "batRuns": 22,
                "batBalls": 18
            },
            "bowlerStriker": {
                "bowlName": "Pat Cummins",
                "bowlOvers": 3.2,
                "bowlWkts": 1
            },
            "currentRunRate": 8.5,
            "recentOvsStats": "1 4 0 W 2 1",
            "matchScoreDetails": {
                "inningsScoreList": [{
                    "score": 120,
                    "wickets": 3,
                    "overs": 14.2
                }]
            },
            "latestPerformance": [{
                "runs": 4,
                "event": "FOUR"
            }]
        },
        "commentaryList": [{
            "commText": "Cummins to Kohli, FOUR, driven beautifully through the covers!",
            "overNumber": 14.2
        }]
    }
    
    result_1 = parser.parse(raw_cricbuzz_data)
    print(f"Parsed Result:\n{json.dumps(result_1, indent=2)}")
    
    # Verify key fields
    assert isinstance(result_1["runs"], int), "runs should be int"
    assert isinstance(result_1["is_wicket"], bool), "is_wicket should be bool"
    assert isinstance(result_1["is_boundary"], bool), "is_boundary should be bool"
    print("PASS: All field types validated")
    
    # =========================================================
    # Test 2: Parse a simpler delivery (dot ball)
    # =========================================================
    print("\n[Test 2] Parsing a dot ball scenario...")
    raw_dot_ball = {
        "batsman": "KL Rahul",
        "bowler": "Mitchell Starc",
        "runs": 0,
        "over": 5.3,
        "is_wicket": False,
        "commText": "Starc to Rahul, no run, defended on the front foot"
    }
    
    result_2 = parser.parse(raw_dot_ball)
    print(f"Parsed Result:\n{json.dumps(result_2, indent=2)}")
    
    assert result_2["runs"] == 0, f"Expected 0 runs, got {result_2['runs']}"
    assert result_2["is_boundary"] == False, "Dot ball should not be a boundary"
    print("PASS: Dot ball parsed correctly")
    
    # =========================================================
    # Test 3: Parse a wicket delivery
    # =========================================================
    print("\n[Test 3] Parsing a wicket delivery...")
    raw_wicket = {
        "batsman": "Hardik Pandya",
        "bowler": "Adam Zampa",
        "runs": 0,
        "over": 12.1,
        "isWicket": True,
        "wktText": "c Maxwell b Zampa",
        "commentary": "Zampa to Pandya, OUT! Caught at mid-off!"
    }
    
    result_3 = parser.parse(raw_wicket)
    print(f"Parsed Result:\n{json.dumps(result_3, indent=2)}")
    
    assert result_3["is_wicket"] == True, "Should detect wicket"
    print("PASS: Wicket parsed correctly")
    
    # =========================================================
    # Test 4: Fallback parser (simulated AI failure)
    # =========================================================
    print("\n[Test 4] Testing fallback parser directly...")
    raw_simple = {
        "striker": "MS Dhoni",
        "bowler": "Rashid Khan",
        "runs": 6,
        "ball_number": 18.4,
        "is_wicket": False
    }
    
    result_4 = parser._fallback_parse(raw_simple)
    print(f"Fallback Result:\n{json.dumps(result_4, indent=2)}")
    
    assert result_4["runs"] == 6, f"Expected 6 runs, got {result_4['runs']}"
    assert result_4["is_boundary"] == True, "Six should be a boundary"
    assert result_4["batsman"] == "MS Dhoni", f"Expected MS Dhoni, got {result_4['batsman']}"
    print("PASS: Fallback parser working correctly")
    
    # =========================================================
    # Test 5: Empty input handling
    # =========================================================
    print("\n[Test 5] Testing empty input...")
    result_5 = parser.parse({})
    print(f"Empty Input Result:\n{json.dumps(result_5, indent=2)}")
    assert result_5["runs"] == 0, "Empty input should default to 0 runs"
    print("PASS: Empty input handled gracefully")

    print("\n--- Parser AI Test Complete ---")
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_parser()
