import sys
import os

# Add src to the path
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from utils.logger import setup_logger
from retrieval.rag import CricketRAG
import yaml

# Loading configuration
def load_config(config_path="config/config.yaml"):
    try:
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return {}
        
CONFIG = load_config()
logger = setup_logger("TestRAGModule")

def test_rag():
    rag = CricketRAG(CONFIG, logger)
    
    print("\n--- Starting Detailed RAG Test ---")
    
    # 1. Seed Database with Historical Events
    print("\nSeeding mock historical data...")
    historical_docs = [
        "T20 match situation: Event 'middle_order_collapse'. Score 120/5 after 15 overs. Run rate is 8.0. Current partnership is 2 runs. Similar situations often resulted in a final score around 150.",
        "T20 match situation: Event 'batting_acceleration'. Score 60/0 after 6.0 overs. Run rate is 10.0. Current partnership is 60 runs. Excellent powerplay foundation.",
        "T20 match situation: Event 'bowling_pressure'. Score 30/2 after 5 overs. Run rate is 6.0. Current partnership is 5 runs. High dot ball frequency."
    ]
    historical_metadatas = [
        {"match_id": "M001", "year": 2023},
        {"match_id": "M002", "year": 2022},
        {"match_id": "M003", "year": 2024}
    ]
    historical_ids = ["hist_001", "hist_002", "hist_003"]
    
    rag.seed_database(historical_docs, historical_metadatas, historical_ids)
    
    # 2. Simulate a current live match event
    print("\nSimulating current match event identical to a collapse...")
    current_match_state = {
        "score": 118,
        "wickets": 5,
        "overs": 14.5,
        "run_rate": 7.9,
        "partnership_runs": 0
    }
    event_type = "middle_order_collapse"
    
    # Show the embedded string
    query_str = rag._format_state_for_embedding(current_match_state, event_type)
    print(f"\nQuery String generated:\n'{query_str}'")
    
    # 3. Retrieve
    print("\nRetrieving Context from Vector DB...")
    
    # We set top_k = 1 for this test to just get the best match
    original_top_k = rag.top_k
    rag.top_k = 1
    
    retrieved_docs = rag.retrieve_context(current_match_state, event_type)
    
    if retrieved_docs:
        print(f"\nTop retrieved document:\n{retrieved_docs[0]}")
    else:
         print("\nFailed to retrieve documents.")
         
    # Restore top_k
    rag.top_k = original_top_k
            
    print("\n--- Detailed RAG Test Complete ---")

if __name__ == "__main__":
    test_rag()
