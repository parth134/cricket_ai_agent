import json
import time
from google import genai

class MatchParser:
    """
    Module 7: Parser AI — Uses Gemini Flash to parse raw cricket API responses
    into structured delivery data that the pipeline can consume.
    """

    # The prompt template instructs the model to extract structured delivery data
    PARSE_PROMPT = """You are a cricket data parser. Given the following raw JSON data from a live cricket API response, extract the current delivery information into a structured format.

**Raw API Data:**
```json
{raw_json}
```

**Instructions:**
1. Analyze the raw data and identify the latest delivery/ball information.
2. Extract the following fields. If a field cannot be determined, use the default value shown.
3. Respond ONLY with a valid JSON object — no markdown, no explanation, no code fences.

**Required output format:**
{{
    "runs": <integer, runs scored on this delivery, default 0>,
    "is_wicket": <boolean, whether a wicket fell, default false>,
    "is_boundary": <boolean, whether it was a 4 or 6, default false>,
    "extras": <integer, extra runs (wides, no-balls, etc.), default 0>,
    "batsman": <string, name of the striker, default "Unknown">,
    "bowler": <string, name of the bowler, default "Unknown">,
    "over": <float, current over in cricket format e.g. 5.3, default 0.0>,
    "commentary": <string, brief ball-by-ball commentary if available, default "">
}}

Respond with ONLY the JSON object."""

    def __init__(self, config: dict, logger):
        self.config = config.get("parser_ai", {})
        self.logger = logger
        self.model_name = self.config.get("model_name", "gemini-2.0-flash")
        self.temperature = self.config.get("temperature", 0.1)
        api_key = self.config.get("api_key", "")

        # Initialize the Gemini client
        try:
            self.client = genai.Client(api_key=api_key)
            self.logger.info(
                f"Parser AI initialized with model: {self.model_name}",
                extra={"event_type": "PARSER_INIT_SUCCESS"}
            )
        except Exception as e:
            self.logger.error(
                f"Failed to initialize Gemini client: {e}",
                extra={"event_type": "PARSER_INIT_ERROR"}
            )
            self.client = None

    def _build_prompt(self, raw_data: dict) -> str:
        """Formats the prompt template with the raw API data."""
        raw_json_str = json.dumps(raw_data, indent=2)
        return self.PARSE_PROMPT.replace("{raw_json}", raw_json_str)

    def _extract_json_from_response(self, response_text: str) -> dict:
        """
        Extracts JSON from the model's response.
        Handles cases where the model may wrap JSON in code fences.
        """
        text = response_text.strip()

        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json or ```) and last line (```)
            json_lines = []
            inside = False
            for line in lines:
                if line.strip().startswith("```") and not inside:
                    inside = True
                    continue
                elif line.strip() == "```" and inside:
                    break
                elif inside:
                    json_lines.append(line)
            text = "\n".join(json_lines)

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            self.logger.warning(
                f"Failed to parse JSON from AI response: {e}. Raw text: {text[:200]}",
                extra={"event_type": "PARSER_JSON_ERROR"}
            )
            return None

    def _flatten_dict(self, d: dict, parent_key: str = '', sep: str = '.') -> dict:
        """Recursively flattens a nested dictionary for key searching."""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(self._flatten_dict(v, new_key, sep=sep).items())
            elif isinstance(v, list) and len(v) > 0 and isinstance(v[0], dict):
                # Flatten the first element of list-of-dicts (e.g., commentaryList[0])
                items.extend(self._flatten_dict(v[0], new_key, sep=sep).items())
            else:
                items.append((new_key, v))
        return dict(items)

    def _find_value(self, flat: dict, candidates: list, default=None):
        """Searches a flattened dict for any key ending with a candidate name."""
        for candidate in candidates:
            for key, value in flat.items():
                # Match on the leaf key name (case-insensitive)
                leaf = key.split('.')[-1]
                if leaf.lower() == candidate.lower():
                    return value
        return default

    def _fallback_parse(self, raw_data: dict) -> dict:
        """
        Rule-based fallback parser for when the AI call fails.
        Handles both flat and deeply nested API response structures.
        """
        self.logger.info(
            "Using fallback rule-based parser.",
            extra={"event_type": "PARSER_FALLBACK"}
        )

        result = {
            "runs": 0,
            "is_wicket": False,
            "is_boundary": False,
            "extras": 0,
            "batsman": "Unknown",
            "bowler": "Unknown",
            "over": 0.0,
            "commentary": ""
        }

        if not raw_data:
            return result

        # Flatten the entire nested structure for searching
        flat = self._flatten_dict(raw_data)

        # Runs — check latestPerformance first, then flat keys
        runs_val = self._find_value(flat, ["batRuns", "runs", "bat_runs", "runs_scored"])
        # For nested Cricbuzz, check latestPerformance
        if "latestPerformance" in raw_data.get("miniscore", {}):
            perf_list = raw_data["miniscore"]["latestPerformance"]
            if perf_list and isinstance(perf_list, list) and len(perf_list) > 0:
                runs_val = perf_list[0].get("runs", runs_val)
        if runs_val is not None:
            try:
                result["runs"] = int(runs_val)
            except (ValueError, TypeError):
                pass

        # Wicket
        wicket_val = self._find_value(flat, ["isWicket", "is_wicket", "wicket", "wktText"])
        if wicket_val is not None:
            result["is_wicket"] = bool(wicket_val) if not isinstance(wicket_val, str) else len(str(wicket_val)) > 0

        # Boundary — check event field or runs value
        event_val = self._find_value(flat, ["event"])
        if event_val and str(event_val).upper() in ("FOUR", "SIX", "BOUNDARY"):
            result["is_boundary"] = True
        elif result["runs"] in (4, 6):
            result["is_boundary"] = True

        boundary_val = self._find_value(flat, ["is_boundary", "isBoundary", "boundary"])
        if boundary_val is not None:
            result["is_boundary"] = bool(boundary_val)

        # Extras
        extras_val = self._find_value(flat, ["extras", "extra_runs", "extraRuns"])
        if extras_val is not None:
            try:
                result["extras"] = int(extras_val)
            except (ValueError, TypeError):
                pass

        # Batsman
        batsman_val = self._find_value(flat, ["batName", "batsman", "striker", "batsmanName"])
        if batsman_val is not None:
            result["batsman"] = str(batsman_val)

        # Bowler
        bowler_val = self._find_value(flat, ["bowlName", "bowler", "bowlerName"])
        if bowler_val is not None:
            result["bowler"] = str(bowler_val)

        # Over
        over_val = self._find_value(flat, ["overNumber", "over", "overs", "overNum", "ball_number", "bowlOvers"])
        if over_val is not None:
            try:
                result["over"] = float(over_val)
            except (ValueError, TypeError):
                pass

        # Commentary
        comm_val = self._find_value(flat, ["commText", "commentary", "comm_text", "text"])
        if comm_val is not None:
            result["commentary"] = str(comm_val)

        return result

    def parse(self, raw_data: dict) -> dict:
        """
        Main entry point. Parses raw API data into a structured delivery dict.
        Uses Gemini Flash as primary parser with rule-based fallback.
        """
        if not raw_data:
            self.logger.warning(
                "Empty raw data received. Nothing to parse.",
                extra={"event_type": "PARSER_EMPTY_INPUT"}
            )
            return self._fallback_parse({})

        # Try AI-powered parsing first
        if self.client:
            try:
                prompt = self._build_prompt(raw_data)
                start_time = time.time()

                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config={
                        "temperature": self.temperature
                    }
                )

                latency_ms = int((time.time() - start_time) * 1000)

                if response and response.text:
                    self.logger.info(
                        f"Gemini parse completed. Latency: {latency_ms}ms",
                        extra={"event_type": "PARSER_AI_SUCCESS"}
                    )

                    parsed = self._extract_json_from_response(response.text)
                    if parsed:
                        # Validate required fields exist and have correct types
                        validated = self._validate_parsed_data(parsed)
                        return validated

                    self.logger.warning(
                        "AI returned unparseable response. Falling back.",
                        extra={"event_type": "PARSER_AI_INVALID_RESPONSE"}
                    )
                else:
                    self.logger.warning(
                        f"Empty AI response. Latency: {latency_ms}ms",
                        extra={"event_type": "PARSER_AI_EMPTY_RESPONSE"}
                    )

            except Exception as e:
                self.logger.error(
                    f"Gemini API call failed: {e}",
                    extra={"event_type": "PARSER_AI_ERROR"}
                )

        # Fallback to rule-based parsing
        return self._fallback_parse(raw_data)

    def _validate_parsed_data(self, parsed: dict) -> dict:
        """Ensures all expected fields exist with correct types."""
        validated = {
            "runs": int(parsed.get("runs", 0)),
            "is_wicket": bool(parsed.get("is_wicket", False)),
            "is_boundary": bool(parsed.get("is_boundary", False)),
            "extras": int(parsed.get("extras", 0)),
            "batsman": str(parsed.get("batsman", "Unknown")),
            "bowler": str(parsed.get("bowler", "Unknown")),
            "over": float(parsed.get("over", 0.0)),
            "commentary": str(parsed.get("commentary", ""))
        }

        # Auto-detect boundary from runs if not explicitly set
        if validated["runs"] in (4, 6) and not validated["is_boundary"]:
            validated["is_boundary"] = True

        return validated
