import os
import time
import chromadb

class CricketRAG:
    def __init__(self, config: dict, logger):
        self.config = config.get("retrieval", {})
        self.logger = logger
        self.db_path = self.config.get("db_path", "data/chromadb")
        self.collection_name = self.config.get("collection_name", "historical_matches")
        self.top_k = self.config.get("top_k", 3)
        
        # Initialize ChromaDB client
        os.makedirs(self.db_path, exist_ok=True)
        try:
            self.client = chromadb.PersistentClient(path=self.db_path)
            # Create or get the collection
            self.collection = self.client.get_or_create_collection(name=self.collection_name)
            self.logger.info(f"Connected to ChromaDB collection: {self.collection_name}", extra={"event_type": "DB_CONNECT_SUCCESS"})
        except Exception as e:
            self.logger.error(f"Failed to connect to ChromaDB: {e}", extra={"event_type": "DB_CONNECT_ERROR"})
            self.collection = None

    def _format_state_for_embedding(self, match_state: dict, event_type: str) -> str:
        """
        Formats the numeric match state into a semantic string for better embedding and retrieval.
        A consistent format helps the embedding model match similar situations.
        """
        score = match_state.get('score', 0)
        wickets = match_state.get('wickets', 0)
        overs = match_state.get('overs', 0.0)
        run_rate = match_state.get('run_rate', 0.0)
        required_run_rate = match_state.get('required_run_rate', 0.0)
        partnership = match_state.get('partnership_runs', 0)
        
        # Construct the contextual text
        context_str = f"T20 match situation: Event '{event_type}'. "
        context_str += f"Score {score}/{wickets} after {overs} overs. "
        context_str += f"Run rate is {run_rate}. "
        
        if required_run_rate > 0:
            context_str += f"Required run rate is {required_run_rate}. "
            
        context_str += f"Current partnership is {partnership} runs."
        
        return context_str
        
    def retrieve_context(self, match_state: dict, event_type: str) -> list:
        """
        Retrieves the top-k most similar historical situations from the vector DB.
        """
        if not self.collection:
            self.logger.warning("ChromaDB collection unavailable. Skipping retrieval.", extra={"event_type": "DB_UNAVAILABLE"})
            return []
            
        query_text = self._format_state_for_embedding(match_state, event_type)
        
        try:
            start_time = time.time()
            
            # Query the database
            results = self.collection.query(
                query_texts=[query_text],
                n_results=self.top_k
            )
            
            latency_ms = int((time.time() - start_time) * 1000)
            
            self.logger.info(
                f"Vector retrieval successful. Latency: {latency_ms}ms",
                extra={"event_type": "RAG_QUERY_SUCCESS"}
            )
            
            # The structure of results is a dict containing lists of lists:
            # {'documents': [['doc1', 'doc2']], 'metadatas': [[{...}, {...}]], 'distances': [[0.1, 0.2]]}
            
            retrieved_docs = []
            if results and 'documents' in results and len(results['documents']) > 0:
                 # We only passed one query_text, so take the first inner list
                 for doc in results['documents'][0]:
                     retrieved_docs.append(doc)
                     
            return retrieved_docs
            
        except Exception as e:
            self.logger.error(f"Error during RAG retrieval: {e}", extra={"event_type": "RAG_QUERY_ERROR"})
            return []
            
    def seed_database(self, documents: list, metadatas: list, ids: list):
        """Helper to inject historical data into the database."""
        if not self.collection:
            return
            
        try:
            # Upsert will insert or update existing records based on ID
            self.collection.upsert(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            self.logger.info(f"Seeded {len(documents)} records into {self.collection_name}", extra={"event_type": "DB_SEED_SUCCESS"})
        except Exception as e:
            self.logger.error(f"Failed to seed database: {e}", extra={"event_type": "DB_SEED_ERROR"})
