import time
import json
import os
import hashlib
from src.watcher.rapidapi_client import RapidAPIClient

class MatchWatcher:
    def __init__(self, config: dict, logger):
        self.config = config.get("watcher", {})
        self.logger = logger
        
        # API Client setup
        api_key = self.config.get("rapidapi_key", "")
        host = self.config.get("rapidapi_host", "")
        self.endpoint_url = self.config.get("endpoint_url", "")
        self.polling_interval = self.config.get("polling_interval_seconds", 5)
        self.output_file = self.config.get("output_file", "data/current_ball.json")
        
        self.client = RapidAPIClient(api_key, host, logger)
        
        # State tracking
        self.last_ball_hash = None
        self.is_running = False

    def _generate_ball_hash(self, ball_data: dict) -> str:
        """
        Generates a hash of the current ball data to detect changes.
        In a real scenario, you'd extract specific fields (e.g., matchId, ballId, score).
        For simplicity, we serialize the whole dict.
        """
        # Ensure consistent ordering for hashing
        serialized = json.dumps(ball_data, sort_keys=True)
        return hashlib.md5(serialized.encode('utf-8')).hexdigest()

    def process_match_data(self, data: dict):
        """
        Processes the raw JSON response to detect new deliveries.
        """
        if not data:
            return

        # 1. Simulate extracting the "current ball" or "latest state" from the complex API response
        # In actual implementation, parse the `data` to find the newest delivery.
        # Here, we treat the incoming `data` as the current state directly for the skeleton.
        current_ball_data = data
        
        # 2. Check for changes
        current_hash = self._generate_ball_hash(current_ball_data)
        
        if self.last_ball_hash != current_hash:
            # New delivery or update detected!
            self.logger.info(
                "New delivery detected or match state updated.",
                extra={"event_type": "NEW_DELIVERY_DETECTED"}
            )
            
            # 3. Write to file
            os.makedirs(os.path.dirname(self.output_file), exist_ok=True)
            try:
                with open(self.output_file, 'w') as f:
                    json.dump(current_ball_data, f, indent=2)
                self.logger.info(
                    f"Saved current ball data to {self.output_file}",
                    extra={"event_type": "DATA_SAVED"}
                )
            except Exception as e:
                self.logger.error(
                    f"Failed to write ball data to {self.output_file}: {e}",
                    extra={"event_type": "FILE_WRITE_ERROR"}
                )
            
            # Update state
            self.last_ball_hash = current_hash
        else:
            # No change
            self.logger.debug(
                "No change in match state since last poll.",
                extra={"event_type": "POLL_NO_CHANGE"}
            )

    def start(self):
        """
        Starts the polling loop.
        """
        self.is_running = True
        self.logger.info(
            f"Starting MatchWatcher polling every {self.polling_interval} seconds.",
            extra={"event_type": "WATCHER_START"}
        )
        
        try:
            while self.is_running:
                self.logger.info("Initiating API poll...", extra={"event_type": "API_POLL_START"})
                
                # Fetch data
                match_data = self.client.fetch_data(self.endpoint_url)
                
                # Process data
                if match_data:
                    self.process_match_data(match_data)
                
                # Sleep
                time.sleep(self.polling_interval)
                
        except KeyboardInterrupt:
            self.stop()
            
    def stop(self):
        """Stops the polling loop."""
        self.is_running = False
        self.logger.info("Stopping MatchWatcher.", extra={"event_type": "WATCHER_STOP"})
