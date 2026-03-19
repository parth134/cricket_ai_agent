import json
import time
import os

class ReplayEngine:
    """
    Module 10: Replay Mode — Feeds historical match data offline through
    the full pipeline (StateEngine -> EventDetector -> EventGuard -> RAG ->
    Analyst -> Output) for testing and demo without a live API.
    """

    def __init__(self, config: dict, logger, state_engine, event_detector,
                 event_guard, rag, analyst, output_engine):
        self.config = config.get("replay", {})
        self.logger = logger
        self.replay_file = self.config.get("replay_file", "data/sample_replay.json")
        self.delay_seconds = self.config.get("delay_seconds", 1.0)
        self.use_ai = self.config.get("use_ai_commentary", False)

        # Pipeline components
        self.state_engine = state_engine
        self.event_detector = event_detector
        self.event_guard = event_guard
        self.rag = rag
        self.analyst = analyst
        self.output_engine = output_engine

        # Replay state
        self.deliveries = []
        self.match_info = {}
        self.is_running = False
        self.total_events_generated = 0
        self.total_commentaries_delivered = 0

        self.logger.info(
            f"ReplayEngine initialized. File: {self.replay_file}, Delay: {self.delay_seconds}s",
            extra={"event_type": "REPLAY_INIT_SUCCESS"}
        )

    def load_replay_data(self, replay_file: str = None) -> bool:
        """Loads the replay JSON file containing match deliveries."""
        file_path = replay_file or self.replay_file

        if not os.path.exists(file_path):
            self.logger.error(
                f"Replay file not found: {file_path}",
                extra={"event_type": "REPLAY_FILE_NOT_FOUND"}
            )
            return False

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.match_info = data.get("match_info", {})
            self.deliveries = data.get("deliveries", [])

            # Set target in state engine if available
            target = self.match_info.get("target", 0)
            if target > 0:
                self.state_engine.state["target"] = target

            self.logger.info(
                f"Loaded {len(self.deliveries)} deliveries from {file_path}",
                extra={"event_type": "REPLAY_DATA_LOADED"}
            )
            return True

        except (json.JSONDecodeError, Exception) as e:
            self.logger.error(
                f"Failed to load replay data: {e}",
                extra={"event_type": "REPLAY_LOAD_ERROR"}
            )
            return False

    def _process_single_delivery(self, ball_data: dict, ball_number: int):
        """Processes one delivery through the full pipeline."""
        batsman = ball_data.get("batsman", "Unknown")
        bowler = ball_data.get("bowler", "Unknown")
        runs = ball_data.get("runs", 0)

        self.logger.info(
            f"Replay Ball #{ball_number}: {bowler} to {batsman}",
            extra={"event_type": "REPLAY_DELIVERY"}
        )

        # Step 1: State Engine — update match state
        self.state_engine.process_delivery(ball_data)
        current_state = dict(self.state_engine.state)

        # Step 2: Event Detector — check for events
        events = self.event_detector.detect_events(current_state, ball_data)
        self.total_events_generated += len(events)

        # Step 3: Process each event through the rest of the pipeline
        for event in events:
            # Step 3a: Event Guard — deduplicate
            if not self.event_guard.should_process(event):
                continue

            event_type = event.get("event_type", "unknown")

            # Step 3b: RAG — retrieve historical context
            historical_context = []
            if self.rag:
                historical_context = self.rag.retrieve_context(current_state, event_type)

            # Step 3c: Analyst — generate commentary
            # Inject ball_data into event for the analyst
            event["ball_data"] = ball_data
            analysis_result = self.analyst.analyze(event, current_state, historical_context)

            # Step 3d: Output — deliver commentary
            self.output_engine.deliver(event_type, current_state, analysis_result)
            self.total_commentaries_delivered += 1

    def run(self, replay_file: str = None, delay_override: float = None):
        """
        Main entry point. Runs the full replay through the pipeline.

        Args:
            replay_file: Optional override for the replay file path
            delay_override: Optional override for delay between deliveries
        """
        # Load data
        if not self.load_replay_data(replay_file):
            return

        delay = delay_override if delay_override is not None else self.delay_seconds
        self.is_running = True

        # Write session header
        self.output_engine.write_session_header(self.match_info)

        self.logger.info(
            f"Starting replay: {self.match_info.get('team1', '?')} vs {self.match_info.get('team2', '?')}",
            extra={"event_type": "REPLAY_START"}
        )

        try:
            for i, delivery in enumerate(self.deliveries):
                if not self.is_running:
                    break

                self._process_single_delivery(delivery, i + 1)

                # Delay between deliveries (skip on last delivery)
                if delay > 0 and i < len(self.deliveries) - 1:
                    time.sleep(delay)

        except KeyboardInterrupt:
            self.logger.info(
                "Replay interrupted by user.",
                extra={"event_type": "REPLAY_INTERRUPTED"}
            )

        self.is_running = False

        # Print summary
        summary = self.get_replay_summary()
        self.logger.info(summary, extra={"event_type": "REPLAY_COMPLETE"})

        return summary

    def stop(self):
        """Stops the replay."""
        self.is_running = False
        self.logger.info("Replay stopped.", extra={"event_type": "REPLAY_STOP"})

    def get_replay_summary(self) -> str:
        """Returns a summary of the replay session."""
        state = self.state_engine.state
        lines = [
            "=" * 50,
            "  REPLAY SUMMARY",
            "=" * 50,
            f"  Deliveries:  {len(self.deliveries)}",
            f"  Final Score: {state.get('score', 0)}/{state.get('wickets', 0)} ({state.get('overs', 0)} ov)",
            f"  Run Rate:    {state.get('run_rate', 0)}",
            f"  Events:      {self.total_events_generated}",
            f"  Commentaries:{self.total_commentaries_delivered}",
            "=" * 50,
        ]
        summary = "\n".join(lines)
        print(summary)
        return summary
