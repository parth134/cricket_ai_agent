import sys
import os
import json

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from output.output import CommentaryOutput
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}

CONFIG = load_config()
logger = setup_logger("TestOutputModule")

def test_output():
    # Use a test-specific output file to avoid polluting real reports
    CONFIG["output"]["commentary_file"] = "test_commentary.log"
    output_engine = CommentaryOutput(CONFIG, logger)

    print("\n--- Starting Commentary Output Engine Test ---")

    # =========================================================
    # Test 1: Session header
    # =========================================================
    print("\n[Test 1] Writing session header...")
    output_engine.write_session_header({
        "team1": "India",
        "team2": "Australia",
        "format": "T20I",
        "venue": "MCG, Melbourne"
    })
    print("PASS: Session header written")

    # =========================================================
    # Test 2: Wicket commentary delivery
    # =========================================================
    print("\n[Test 2] Delivering wicket commentary...")
    output_engine.deliver(
        event_type="wicket",
        match_state={
            "score": 95, "wickets": 4, "overs": 12.3,
            "run_rate": 7.7, "required_run_rate": 10.5,
            "partnership_runs": 0
        },
        analysis_result={
            "commentary": "A crucial wicket falls! Virat Kohli departs with the score at 95/4 after 12.3 overs. The bowling side will be thrilled.",
            "source": "fallback",
            "latency_ms": 0,
            "event_type": "wicket"
        }
    )
    assert output_engine.commentary_count == 1, "Should have 1 commentary"
    print("PASS: Wicket commentary delivered")

    # =========================================================
    # Test 3: Six commentary delivery
    # =========================================================
    print("\n[Test 3] Delivering six commentary...")
    output_engine.deliver(
        event_type="six",
        match_state={
            "score": 156, "wickets": 3, "overs": 17.4,
            "run_rate": 8.8, "required_run_rate": 0.0,
            "partnership_runs": 45
        },
        analysis_result={
            "commentary": "SIX! Hardik Pandya launches it into the stands! A massive blow that takes the score to 156/3.",
            "source": "ai",
            "latency_ms": 1250,
            "event_type": "six"
        }
    )
    assert output_engine.commentary_count == 2, "Should have 2 commentaries"
    print("PASS: Six commentary delivered")

    # =========================================================
    # Test 4: Collapse commentary
    # =========================================================
    print("\n[Test 4] Delivering collapse commentary...")
    output_engine.deliver(
        event_type="middle_order_collapse",
        match_state={
            "score": 78, "wickets": 6, "overs": 11.2,
            "run_rate": 6.9, "required_run_rate": 12.8,
            "partnership_runs": 0
        },
        analysis_result={
            "commentary": "The wheels are coming off here! Another wicket and the batting side is in trouble at 78/6. A middle-order collapse is unfolding.",
            "source": "fallback",
            "latency_ms": 0,
            "event_type": "middle_order_collapse"
        }
    )
    print("PASS: Collapse commentary delivered")

    # =========================================================
    # Test 5: File output verification
    # =========================================================
    print("\n[Test 5] Verifying file output...")
    output_path = output_engine.output_path
    assert os.path.exists(output_path), f"Output file {output_path} should exist"

    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "CRICKET AI COMMENTARY ENGINE" in content, "File should contain session header"
    assert "95/4" in content, "File should contain wicket score"
    assert "156/3" in content, "File should contain six score"
    assert "78/6" in content, "File should contain collapse score"
    assert "[W]" in content, "File should contain wicket icon"
    assert "[6]" in content, "File should contain six icon"

    line_count = len(content.strip().split("\n"))
    print(f"Output file has {line_count} lines")
    print("PASS: File output verified")

    # =========================================================
    # Test 6: Session summary
    # =========================================================
    print("\n[Test 6] Session summary...")
    summary = output_engine.get_session_summary()
    print(f"Summary: {summary}")
    assert "3" in summary, "Should report 3 commentary entries"
    print("PASS: Session summary correct")

    # =========================================================
    # Test 7: File-only mode
    # =========================================================
    print("\n[Test 7] Testing file-only mode...")
    CONFIG["output"]["commentary_file"] = "test_file_only.log"
    file_only_engine = CommentaryOutput(CONFIG, logger)
    file_only_engine.mode = "file"

    file_only_engine.deliver(
        event_type="boundary",
        match_state={"score": 20, "wickets": 0, "overs": 3.1, "run_rate": 6.5},
        analysis_result={
            "commentary": "FOUR! Through the covers.",
            "source": "fallback",
            "latency_ms": 0,
            "event_type": "boundary"
        }
    )
    assert os.path.exists(file_only_engine.output_path), "File-only output should exist"
    print("PASS: File-only mode works")

    # Cleanup test files
    for f in ["test_commentary.log", "test_file_only.log"]:
        path = os.path.join(output_engine.output_dir, f)
        if os.path.exists(path):
            os.remove(path)
    print("\nTest files cleaned up.")

    print("\n--- Commentary Output Engine Test Complete ---")
    print("\nAll tests passed!")

if __name__ == "__main__":
    test_output()
