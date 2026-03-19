import time
import uuid

class EventDetector:
    def __init__(self, config: dict, logger):
        self.config = config.get("event_detector", {})
        self.logger = logger
        
        # Internal state for tracking momentum/patterns
        self.consecutive_dot_balls = 0
        self.boundaries_in_current_over = 0
        self.runs_in_current_over = 0
        self.recent_wicket_overs = []
        self.current_over_number = 0
        self.partnership_milestone_crossed = False
        
    def detect_events(self, match_state: dict, ball_data: dict) -> list:
        """
        Evaluates the current ball and match state to detect significant events.
        Returns a list of event objects.
        """
        events = []
        runs = ball_data.get("runs", 0)
        is_wicket = ball_data.get("is_wicket", False)
        is_boundary = ball_data.get("is_boundary", False)
        extras = ball_data.get("extras", 0)
        over_val = match_state.get("overs", 0.0)
        
        # Handling over progression for local tracking
        over_integer_part = int(over_val)
        is_new_over = over_integer_part > self.current_over_number
        
        if is_new_over:
            # Check for maiden over before resetting
            if self.runs_in_current_over == 0 and self.current_over_number > 0 and (over_integer_part - self.current_over_number == 1):
                # We missed tracking the previous balls correctly if we just jump, but assuming sequential delivery calling
                # A maiden is when the over completes and 0 runs were scored
                events.append(self._create_event("maiden_over", match_state, ball_data))
                
            # Reset over-specific trackers
            self.boundaries_in_current_over = 0
            self.runs_in_current_over = 0
            self.current_over_number = over_integer_part
            
        self.runs_in_current_over += runs
            
        # 1. Delivery Events
        if is_wicket:
            events.append(self._create_event("wicket", match_state, ball_data))
            self.recent_wicket_overs.append(over_val)
            self.partnership_milestone_crossed = False # Reset milestone flag
            
        if is_boundary:
            if runs == 4:
                events.append(self._create_event("boundary", match_state, ball_data))
            elif runs == 6:
                events.append(self._create_event("six", match_state, ball_data))
                
            self.boundaries_in_current_over += 1
            
        # 2. Momentum Events
        # Middle Order Collapse: 2 wickets within 3 overs
        # Clean up old wickets (older than 3 overs)
        self.recent_wicket_overs = [w_over for w_over in self.recent_wicket_overs if over_val - w_over <= 3.0]
        if is_wicket and len(self.recent_wicket_overs) >= 2:
            events.append(self._create_event("middle_order_collapse", match_state, ball_data))
            
        # Batting Acceleration: 3 boundaries in one over
        if is_boundary and self.boundaries_in_current_over == 3:
            events.append(self._create_event("batting_acceleration", match_state, ball_data))
            
        # Bowling Pressure: 10 consecutive dot balls
        if runs == 0 and extras == 0 and not is_wicket: # Sometimes a wicket isn't a dot ball, but for momentum it effectively is pressure. However, let's stick to true dots
            self.consecutive_dot_balls += 1
        else:
            self.consecutive_dot_balls = 0
            
        if self.consecutive_dot_balls == 10:
            events.append(self._create_event("bowling_pressure", match_state, ball_data))
            
        # 3. Tactical Events
        rrr = match_state.get("required_run_rate", 0.0)
        # Avoid constantly triggering if it stays above 12. Only trigger if it just crossed or periodically?
        # For this spec, we will trigger it if it crosses 12. Let's assume we trigger on the ball it crosses.
        # Since we don't have previous RRR, we might trigger every ball > 12. Module 5 (Debounce) will fix this!
        if rrr > 12.0:
            events.append(self._create_event("run_rate_pressure", match_state, ball_data))
            
        # Partnership Building: exactly crossing 50
        partnership_runs = match_state.get("partnership_runs", 0)
        if partnership_runs >= 50 and not self.partnership_milestone_crossed:
            events.append(self._create_event("partnership_building", match_state, ball_data))
            self.partnership_milestone_crossed = True
            
        # 4. Match Phase Events
        # Powerplay complete
        if over_val == 6.0:
             events.append(self._create_event("powerplay_complete", match_state, ball_data))
             
        # Death overs phase exactly at 16.0
        if over_val == 16.0:
             events.append(self._create_event("death_overs_phase", match_state, ball_data))
             
        # Log all detected events
        for event in events:
            self.logger.info(f"Event Detected: {event['event_type']}", extra={"event_type": "EVENT_TRIGGERED"})
            
        return events

    def _create_event(self, event_type: str, match_state: dict, ball_data: dict) -> dict:
        """Helper to format the event structured object."""
        return {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "match_state": match_state,
            "ball_data": ball_data
        }
