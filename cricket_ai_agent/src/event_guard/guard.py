import time

class EventGuard:
    def __init__(self, config: dict, logger):
        self.config = config.get("event_guard", {})
        self.logger = logger
        self.time_window_seconds = self.config.get("time_window_seconds", 300)
        
        # Store for seen events: hash -> timestamp
        self.seen_events = {}
        
    def _generate_event_hash(self, event_type: str, match_state: dict) -> str:
        """
        Creates a unique hash for an event based on its type and current match context.
        This ensures that e.g. 'run_rate_pressure' isn't suppressed if it happens again 
        later in the innings with a different score.
        """
        overs = match_state.get("overs", 0.0)
        score = match_state.get("score", 0)
        
        # Combine type, overs, and score. 
        # Using a string combination is simple and effective for this matching.
        return f"{event_type}_{overs}_{score}"
        
    def should_process(self, event: dict) -> bool:
        """
        Evaluates if the event should be processed or suppressed as a duplicate.
        """
        event_type = event.get("event_type", "UNKNOWN")
        match_state = event.get("match_state", {})
        
        event_hash = self._generate_event_hash(event_type, match_state)
        current_time = time.time()
        
        # Clean up old events to prevent memory leak over long runs
        self._cleanup_old_events(current_time)
        
        if event_hash in self.seen_events:
            last_seen_time = self.seen_events[event_hash]
            time_elapsed = current_time - last_seen_time
            
            if time_elapsed < self.time_window_seconds:
                self.logger.info(
                    f"Suppressed duplicate event: {event_type} (Hash: {event_hash}). Elapsed: {time_elapsed:.1f}s",
                    extra={"event_type": "EVENT_DUPLICATE_SUPPRESSED"}
                )
                return False
                
        # Event is new or past the time window
        self.seen_events[event_hash] = current_time
        return True
        
    def _cleanup_old_events(self, current_time: float):
        """Removes events from the cache that are older than the time window."""
        keys_to_remove = []
        for hash_key, timestamp in self.seen_events.items():
            if current_time - timestamp > self.time_window_seconds:
                keys_to_remove.append(hash_key)
                
        for key in keys_to_remove:
            del self.seen_events[key]
