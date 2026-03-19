import os
import time
from datetime import datetime

class CommentaryOutput:
    """
    Module 9: Commentary Output Engine — Formats and delivers AI-generated
    cricket commentary to console, file, or both. Produces rich, readable
    output with optional metadata display.
    """

    # Event type emoji/icon mapping for visual flair in console
    EVENT_ICONS = {
        "wicket":               "[W]",
        "boundary":             "[4]",
        "six":                  "[6]",
        "maiden_over":          "[M]",
        "middle_order_collapse":"[!!]",
        "batting_acceleration": "[>>]",
        "bowling_pressure":     "[..]",
        "run_rate_pressure":    "[RR]",
        "partnership_building": "[PP]",
        "powerplay_complete":   "[P6]",
        "death_overs_phase":    "[DO]",
    }

    def __init__(self, config: dict, logger):
        self.config = config.get("output", {})
        self.logger = logger
        self.mode = self.config.get("mode", "both")
        self.output_dir = self.config.get("output_dir", "reports")
        self.commentary_file = self.config.get("commentary_file", "match_commentary.log")
        self.show_metadata = self.config.get("show_metadata", True)

        # Build full output path
        self.output_path = os.path.join(self.output_dir, self.commentary_file)

        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)

        # Track commentary count for this session
        self.commentary_count = 0

        self.logger.info(
            f"Commentary Output Engine initialized. Mode: {self.mode}, Output: {self.output_path}",
            extra={"event_type": "OUTPUT_INIT_SUCCESS"}
        )

    def _format_header(self, event_type: str, match_state: dict) -> str:
        """Builds the visual header bar for a commentary entry."""
        icon = self.EVENT_ICONS.get(event_type, "[--]")
        score = match_state.get("score", 0)
        wickets = match_state.get("wickets", 0)
        overs = match_state.get("overs", 0.0)
        run_rate = match_state.get("run_rate", 0.0)

        header = f"{icon} {score}/{wickets} ({overs} ov) | RR: {run_rate}"

        rrr = match_state.get("required_run_rate", 0.0)
        if rrr > 0:
            header += f" | RRR: {rrr}"

        return header

    def _format_metadata(self, analysis_result: dict) -> str:
        """Formats the metadata line (source, latency)."""
        source = analysis_result.get("source", "unknown")
        latency = analysis_result.get("latency_ms", 0)
        source_label = "AI" if source == "ai" else "Template"
        return f"[Source: {source_label} | Latency: {latency}ms]"

    def _format_entry(self, event_type: str, match_state: dict, analysis_result: dict) -> str:
        """
        Assembles one complete commentary entry with header, commentary text,
        and optional metadata.
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        header = self._format_header(event_type, match_state)
        commentary = analysis_result.get("commentary", "")

        separator = "=" * 60
        lines = [
            separator,
            f"  {timestamp}  {header}",
            separator,
            "",
            f"  {commentary}",
            "",
        ]

        if self.show_metadata:
            metadata = self._format_metadata(analysis_result)
            lines.append(f"  {metadata}")
            lines.append("")

        return "\n".join(lines)

    def _write_to_console(self, formatted_entry: str):
        """Outputs commentary to the console."""
        print(formatted_entry)

    def _write_to_file(self, formatted_entry: str):
        """Appends commentary to the output file."""
        try:
            with open(self.output_path, "a", encoding="utf-8") as f:
                f.write(formatted_entry + "\n")
            self.logger.debug(
                f"Commentary written to {self.output_path}",
                extra={"event_type": "OUTPUT_FILE_WRITE"}
            )
        except Exception as e:
            self.logger.error(
                f"Failed to write commentary to file: {e}",
                extra={"event_type": "OUTPUT_FILE_ERROR"}
            )

    def deliver(self, event_type: str, match_state: dict, analysis_result: dict):
        """
        Main entry point. Formats and delivers commentary based on configured mode.

        Args:
            event_type: The type of cricket event (e.g. 'wicket', 'six')
            match_state: Current match state dict
            analysis_result: Dict from MatchAnalyst.analyze() with 'commentary', 'source', 'latency_ms'
        """
        self.commentary_count += 1
        formatted = self._format_entry(event_type, match_state, analysis_result)

        if self.mode in ("console", "both"):
            self._write_to_console(formatted)

        if self.mode in ("file", "both"):
            self._write_to_file(formatted)

        self.logger.info(
            f"Commentary #{self.commentary_count} delivered for '{event_type}'. Mode: {self.mode}",
            extra={"event_type": "COMMENTARY_DELIVERED"}
        )

    def get_session_summary(self) -> str:
        """Returns a summary of the commentary session."""
        return f"Session complete. {self.commentary_count} commentary entries delivered."

    def write_session_header(self, match_info: dict = None):
        """
        Writes a session header at the start of a match/replay.
        Optionally includes match info (teams, format, venue).
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        border = "#" * 60

        lines = [
            "",
            border,
            "#",
            f"#  CRICKET AI COMMENTARY ENGINE",
            f"#  Session started: {timestamp}",
        ]

        if match_info:
            team1 = match_info.get("team1", "Team A")
            team2 = match_info.get("team2", "Team B")
            match_format = match_info.get("format", "T20")
            venue = match_info.get("venue", "")
            lines.append(f"#  {team1} vs {team2} | {match_format}")
            if venue:
                lines.append(f"#  Venue: {venue}")

        lines.append("#")
        lines.append(border)
        lines.append("")

        header = "\n".join(lines)

        if self.mode in ("console", "both"):
            print(header)

        if self.mode in ("file", "both"):
            try:
                with open(self.output_path, "a", encoding="utf-8") as f:
                    f.write(header + "\n")
            except Exception as e:
                self.logger.error(
                    f"Failed to write session header: {e}",
                    extra={"event_type": "OUTPUT_HEADER_ERROR"}
                )
