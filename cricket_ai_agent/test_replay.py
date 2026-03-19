import sys
import os
import json

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from state_engine.state import MatchStateEngine
from event_detector.detector import EventDetector
from event_guard.guard import EventGuard
from retrieval.rag import CricketRAG
from analyst_ai.analyst import MatchAnalyst
from output.output import CommentaryOutput
from replay.replay import ReplayEngine
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}

CONFIG = load_config()
logger = setup_logger("TestReplayModule")

def test_replay():
    print("\n--- Starting Replay Mode End-to-End Test ---")

    # =========================================================
    # Initialize all pipeline components
    # =========================================================
    print("\n[Setup] Initializing full pipeline...")

    state_engine = MatchStateEngine(CONFIG, logger)
    event_detector = EventDetector(CONFIG, logger)
    event_guard = EventGuard(CONFIG, logger)
    rag = CricketRAG(CONFIG, logger)
    analyst = MatchAnalyst(CONFIG, logger)

    # Use test-specific output file
    test_config = dict(CONFIG)
    test_config["output"] = dict(CONFIG.get("output", {}))
    test_config["output"]["commentary_file"] = "test_replay_commentary.log"
    output_engine = CommentaryOutput(test_config, logger)

    print("PASS: All pipeline components initialized")

    # =========================================================
    # Seed RAG with some historical data for better context
    # =========================================================
    print("\n[Setup] Seeding RAG with historical data...")
    rag.seed_database(
        documents=[
            "T20 match situation: Event 'wicket'. Score 17/1 after 2.4 overs. Early wicket in the powerplay changed momentum.",
            "T20 match situation: Event 'six'. Score 13/0 after 1.5 overs. Aggressive start in the powerplay set the tone.",
            "T20 match situation: Event 'boundary'. Score 8/0 after 1.2 overs. Quick runs in the first over."
        ],
        metadatas=[
            {"match_id": "H001", "year": 2024},
            {"match_id": "H002", "year": 2023},
            {"match_id": "H003", "year": 2025}
        ],
        ids=["replay_hist_001", "replay_hist_002", "replay_hist_003"]
    )
    print("PASS: Historical data seeded")

    # =========================================================
    # Test 1: Create ReplayEngine and load data
    # =========================================================
    print("\n[Test 1] Creating ReplayEngine and loading data...")
    replay = ReplayEngine(
        CONFIG, logger,
        state_engine, event_detector, event_guard,
        rag, analyst, output_engine
    )

    loaded = replay.load_replay_data("data/sample_replay.json")
    assert loaded == True, "Should load replay data successfully"
    assert len(replay.deliveries) == 12, f"Expected 12 deliveries, got {len(replay.deliveries)}"
    assert replay.match_info["team1"] == "India", "Team 1 should be India"
    print(f"PASS: Loaded {len(replay.deliveries)} deliveries for {replay.match_info['team1']} vs {replay.match_info['team2']}")

    # =========================================================
    # Test 2: Run the full replay (no delay for speed)
    # =========================================================
    print("\n[Test 2] Running full replay through pipeline...")
    summary = replay.run(delay_override=0)

    # Verify state engine was updated
    final_state = state_engine.state
    assert final_state["score"] > 0, "Score should be updated"
    assert final_state["overs"] > 0, "Overs should be updated"
    assert final_state["wickets"] >= 1, "Should have at least 1 wicket (Rohit out)"
    print(f"PASS: Final score: {final_state['score']}/{final_state['wickets']} ({final_state['overs']} ov)")

    # =========================================================
    # Test 3: Verify events were generated
    # =========================================================
    print(f"\n[Test 3] Verifying events...")
    print(f"Total events generated: {replay.total_events_generated}")
    print(f"Total commentaries delivered: {replay.total_commentaries_delivered}")
    assert replay.total_events_generated > 0, "Should have detected events"
    print("PASS: Events were detected and processed")

    # =========================================================
    # Test 4: Verify output file was created
    # =========================================================
    print(f"\n[Test 4] Verifying output file...")
    output_path = output_engine.output_path
    assert os.path.exists(output_path), f"Output file should exist at {output_path}"

    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "CRICKET AI COMMENTARY ENGINE" in content, "Should have session header"
    assert "India vs Australia" in content, "Should mention teams"
    line_count = len(content.strip().split("\n"))
    print(f"Output file has {line_count} lines")
    print("PASS: Output file verified")

    # =========================================================
    # Test 5: Verify replay summary
    # =========================================================
    print(f"\n[Test 5] Replay summary...")
    assert "REPLAY SUMMARY" in summary, "Summary should include title"
    assert str(final_state["score"]) in summary, "Summary should include final score"
    print("PASS: Replay summary verified")

    # =========================================================
    # Test 6: Missing file handling
    # =========================================================
    print(f"\n[Test 6] Testing missing file handling...")
    result = replay.load_replay_data("data/nonexistent.json")
    assert result == False, "Should return False for missing file"
    print("PASS: Missing file handled gracefully")

    # Cleanup test file
    if os.path.exists(output_path):
        os.remove(output_path)
    print("\nTest files cleaned up.")

    print("\n--- Replay Mode End-to-End Test Complete ---")
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_replay()
