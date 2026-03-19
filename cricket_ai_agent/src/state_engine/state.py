import json
import os
import time

class MatchStateEngine:
    def __init__(self, config: dict, logger):
        self.config = config.get("state_engine", {})
        self.logger = logger
        self.state_file = self.config.get("state_file", "state/match_state.json")
        
        # Internal State Tracking
        self.state = {
            "score": 0,
            "wickets": 0,
            "overs": 0.0,
            "run_rate": 0.0,
            "required_run_rate": 0.0,
            "partnership_runs": 0,
            "last_wicket_time": None,
            "last_boundary_time": None,
            "target": 0 # Used for RRR calculation
        }
        
    def _calculate_overs_from_balls(self, total_balls: int) -> float:
        """Helper to convert total balls to cricket over format (e.g. 5.5)"""
        completed_overs = total_balls // 6
        remaining_balls = total_balls % 6
        return completed_overs + (remaining_balls / 10.0)
        
    def _convert_over_to_balls(self, over_float: float) -> int:
        """Helper to convert over format (5.5) back to total balls"""
        completed = int(over_float)
        balls = round((over_float - completed) * 10)
        return completed * 6 + balls
        
    def process_delivery(self, ball_data: dict):
        """
        Processes a single delivery and updates the match state.
        Expects ball_data to have: runs, is_wicket, is_boundary
        """
        if not ball_data:
            return
            
        # Get data from incoming ball
        runs = ball_data.get("runs", 0)
        is_wicket = ball_data.get("is_wicket", False)
        is_boundary = ball_data.get("is_boundary", False)
        
        # Previous state
        prev_overs = self.state["overs"]
        prev_score = self.state["score"]
        
        # Update Balls and Overs
        total_balls = self._convert_over_to_balls(prev_overs) + 1
        new_overs = self._calculate_overs_from_balls(total_balls)
        self.state["overs"] = new_overs
        
        # Log Over Progression
        if int(new_overs) > int(prev_overs):
            self.logger.info(f"Over Progression: Completed {int(prev_overs) + 1} overs.", extra={"event_type": "OVER_PROGRESSION"})
            
        # Update Score and Partnership
        if runs > 0:
            self.state["score"] += runs
            self.state["partnership_runs"] += runs
            self.logger.info(f"Score changed: +{runs} runs. Total: {self.state['score']}", extra={"event_type": "SCORE_CHANGED"})
            
        # Handle Boundaries
        if is_boundary:
            self.state["last_boundary_time"] = time.time()
            self.logger.info(f"Boundary scored!", extra={"event_type": "BOUNDARY_SCORED"})
            
        # Handle Wickets
        if is_wicket:
            self.state["wickets"] += 1
            self.state["partnership_runs"] = 0
            self.state["last_wicket_time"] = time.time()
            self.logger.info(f"Wicket fallen! Total Wickets: {self.state['wickets']}", extra={"event_type": "WICKET_FALLEN"})
            
        # Update Run Rate (Runs per Over)
        # Avoid division by zero
        overs_completed = total_balls / 6.0
        if overs_completed > 0:
            self.state["run_rate"] = round(self.state["score"] / overs_completed, 2)
            
        # Update Required Run Rate (If target is set)
        if self.state["target"] > 0:
            runs_needed = self.state["target"] - self.state["score"]
            balls_remaining = 120 - total_balls # Assuming T20 for calculation
            if balls_remaining > 0:
                  self.state["required_run_rate"] = round((runs_needed / balls_remaining) * 6, 2)
        
        self.logger.debug("State updated.", extra={"event_type": "STATE_UPDATED"})
        self.save_state()

    def save_state(self):
        """Writes current state to JSON."""
        os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
            self.logger.debug(f"Saved match state to {self.state_file}", extra={"event_type": "STATE_SAVED"})
        except Exception as e:
            self.logger.error(f"Failed to write state: {e}", extra={"event_type": "STATE_WRITE_ERROR"})
