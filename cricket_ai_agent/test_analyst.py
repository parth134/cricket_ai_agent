import sys
import os
import json

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from analyst_ai.analyst import MatchAnalyst
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()
logger = setup_logger("TestAnalystAIModule")

def test_analyst():
    analyst = MatchAnalyst(CONFIG, logger)
    
    print("\n--- Starting Analyst AI Test ---")
    
    # =========================================================
    # Test 1: Wicket event with historical context
    # =========================================================
    print("\n[Test 1] Commentary for a wicket event...")
    event_1 = {
        "event_type": "wicket",
        "ball_data": {
            "runs": 0,
            "is_wicket": True,
            "is_boundary": False,
            "batsman": "Virat Kohli",
            "bowler": "Pat Cummins",
            "over": 12.3,
            "commentary": "Cummins to Kohli, OUT! Edged behind to the keeper!"
        }
    }
    match_state_1 = {
        "score": 95, "wickets": 4, "overs": 12.3,
        "run_rate": 7.7, "required_run_rate": 10.5,
        "partnership_runs": 0
    }
    historical_1 = [
        "T20 match situation: Event 'wicket'. Score 92/4 after 12 overs. Similar collapses led to totals under 140.",
        "T20 match situation: Event 'wicket'. Score 100/3 after 13 overs. Team recovered with a 60-run partnership."
    ]
    
    result_1 = analyst.analyze(event_1, match_state_1, historical_1)
    print(f"Source: {result_1['source']}")
    print(f"Latency: {result_1['latency_ms']}ms")
    print(f"Commentary:\n{result_1['commentary']}")
    
    assert len(result_1["commentary"]) > 0, "Commentary should not be empty"
    assert result_1["event_type"] == "wicket", "Event type should be wicket"
    print("PASS: Wicket commentary generated")
    
    # =========================================================
    # Test 2: Boundary event (six!)
    # =========================================================
    print("\n[Test 2] Commentary for a six...")
    event_2 = {
        "event_type": "six",
        "ball_data": {
            "runs": 6,
            "is_wicket": False,
            "is_boundary": True,
            "batsman": "Hardik Pandya",
            "bowler": "Mitchell Starc"
        }
    }
    match_state_2 = {
        "score": 156, "wickets": 3, "overs": 17.4,
        "run_rate": 8.8, "required_run_rate": 0.0,
        "partnership_runs": 45
    }
    
    result_2 = analyst.analyze(event_2, match_state_2)
    print(f"Source: {result_2['source']}")
    print(f"Commentary:\n{result_2['commentary']}")
    
    assert len(result_2["commentary"]) > 0, "Commentary should not be empty"
    print("PASS: Six commentary generated")
    
    # =========================================================
    # Test 3: Middle order collapse with RAG context
    # =========================================================
    print("\n[Test 3] Commentary for a collapse scenario...")
    event_3 = {
        "event_type": "middle_order_collapse",
        "ball_data": {
            "runs": 0,
            "is_wicket": True,
            "batsman": "KL Rahul",
            "bowler": "Adam Zampa"
        }
    }
    match_state_3 = {
        "score": 78, "wickets": 6, "overs": 11.2,
        "run_rate": 6.9, "required_run_rate": 12.8,
        "partnership_runs": 0
    }
    historical_3 = [
        "T20 match situation: Score 80/6 after 12 overs. Team collapsed to 110 all out.",
        "T20 match situation: Score 75/5 after 10 overs. Lower order counterattack rescued to 155."
    ]
    
    result_3 = analyst.analyze(event_3, match_state_3, historical_3)
    print(f"Source: {result_3['source']}")
    print(f"Commentary:\n{result_3['commentary']}")
    
    assert len(result_3["commentary"]) > 0, "Commentary should not be empty"
    print("PASS: Collapse commentary generated")
    
    # =========================================================
    # Test 4: Partnership building
    # =========================================================
    print("\n[Test 4] Commentary for a partnership milestone...")
    event_4 = {
        "event_type": "partnership_building",
        "ball_data": {
            "runs": 1,
            "batsman": "Rohit Sharma",
            "bowler": "Josh Hazlewood"
        }
    }
    match_state_4 = {
        "score": 110, "wickets": 2, "overs": 13.1,
        "run_rate": 8.4, "required_run_rate": 0.0,
        "partnership_runs": 52
    }
    
    result_4 = analyst.analyze(event_4, match_state_4)
    print(f"Source: {result_4['source']}")
    print(f"Commentary:\n{result_4['commentary']}")
    
    assert "52" in result_4["commentary"] or "50" in result_4["commentary"] or "partnership" in result_4["commentary"].lower(), \
        "Partnership commentary should mention the milestone"
    print("PASS: Partnership commentary generated")
    
    # =========================================================
    # Test 5: Fallback directly
    # =========================================================
    print("\n[Test 5] Testing fallback commentary directly...")
    result_5_commentary = analyst._fallback_commentary(
        {"event_type": "bowling_pressure", "ball_data": {}},
        {"score": 42, "wickets": 2, "overs": 8.0, "run_rate": 5.25,
         "required_run_rate": 9.5, "partnership_runs": 12}
    )
    print(f"Fallback Result:\n{result_5_commentary}")
    
    assert "42" in result_5_commentary, "Fallback should include the score"
    assert len(result_5_commentary) > 50, "Fallback commentary should be substantial"
    print("PASS: Fallback commentary working")
    
    # =========================================================
    # Test 6: Unknown event type (default template)
    # =========================================================
    print("\n[Test 6] Testing unknown event type...")
    result_6 = analyst.analyze(
        {"event_type": "some_new_event", "ball_data": {}},
        {"score": 100, "wickets": 3, "overs": 12.0, "run_rate": 8.33, 
         "required_run_rate": 0, "partnership_runs": 30}
    )
    print(f"Source: {result_6['source']}")
    print(f"Commentary:\n{result_6['commentary']}")
    
    assert len(result_6["commentary"]) > 0, "Should have default commentary"
    print("PASS: Unknown event handled gracefully")

    print("\n--- Analyst AI Test Complete ---")
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_analyst()
