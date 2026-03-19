import time
import json
from google import genai

class MatchAnalyst:
    """
    Module 8: Analyst AI — Uses Gemini Pro to generate rich, context-aware
    cricket commentary from events, match state, and historical RAG context.
    """

    COMMENTARY_PROMPT = """You are an expert cricket commentator and analyst, known for delivering insightful, engaging, and emotionally resonant match commentary. Your style blends statistical awareness with storytelling.

**Current Match Situation:**
- Score: {score}/{wickets} after {overs} overs
- Current Run Rate: {run_rate}
- Required Run Rate: {required_run_rate}
- Partnership: {partnership_runs} runs
- Event Type: {event_type}

**Ball Details:**
{ball_details}

**Historical Context (similar past situations):**
{historical_context}

**Instructions:**
1. Generate a compelling commentary paragraph (3-5 sentences) for this moment.
2. Reference the historical context naturally if relevant — draw parallels.
3. Capture the emotion and tension of the moment.
4. Include tactical insight where appropriate.
5. If it's a wicket, convey the drama. If it's a boundary, convey the excitement.
6. For momentum shifts (collapse, acceleration, pressure), analyze the strategic implications.
7. Do NOT use generic phrases. Be specific to the situation.

**Generate your commentary now:**"""

    FALLBACK_TEMPLATES = {
        "wicket": "A crucial wicket falls! {batsman} departs with the score at {score}/{wickets} after {overs} overs. The bowling side will be thrilled as this breakthrough could shift the momentum significantly. The new batter faces a challenging situation with the run rate at {run_rate}.",
        "boundary": "FOUR! {batsman} finds the boundary with a crisp stroke. The score moves to {score}/{wickets} with the run rate now at {run_rate}. The crowd comes alive as the batting side keeps the scoreboard ticking over nicely.",
        "six": "SIX! {batsman} launches it into the stands! A massive blow that takes the score to {score}/{wickets}. That's the kind of shot that can turn a match on its head. Run rate climbs to {run_rate}.",
        "middle_order_collapse": "The wheels are coming off here! Another wicket falls and the batting side is in serious trouble at {score}/{wickets} after {overs} overs. A middle-order collapse is unfolding, reminiscent of many famous batting collapses in T20 history.",
        "batting_acceleration": "The floodgates have opened! Three boundaries in this over as the batting side shifts gears dramatically. Score races to {score}/{wickets} with the run rate now a commanding {run_rate}. The bowler is under immense pressure.",
        "bowling_pressure": "Dot ball pressure is building here. Ten consecutive deliveries without a run scored — the bowlers are squeezing the life out of this innings. Score stuck at {score}/{wickets} after {overs} overs. Something has to give.",
        "run_rate_pressure": "The required rate has soared above 12 an over now. At {score}/{wickets} after {overs} overs, the batting side needs {required_run_rate} per over. The equation is getting steeper with every dot ball.",
        "partnership_building": "This partnership has now crossed the 50-run mark! {partnership_runs} runs together and counting. A composed stand that has stabilized the innings at {score}/{wickets}. The bowling captain will be looking for a breakthrough.",
        "powerplay_complete": "End of the powerplay! The batting side finishes the first six overs at {score}/{wickets} with a run rate of {run_rate}. The field spreads now, and the tactical chess match enters its next phase.",
        "death_overs_phase": "We're into the death overs! Score is {score}/{wickets} with four overs remaining. This is where matches are won and lost in T20 cricket. Every ball is precious from here.",
        "maiden_over": "A maiden over! Outstanding discipline from the bowler. Not a single run conceded in six deliveries. The score remains {score}/{wickets} after {overs} overs. That's the kind of over that can turn the tide.",
        "default": "An interesting moment in the match here at {score}/{wickets} after {overs} overs. The run rate stands at {run_rate} as both sides look to gain an advantage in this crucial phase of the game."
    }

    def __init__(self, config: dict, logger):
        self.config = config.get("analyst_ai", {})
        self.logger = logger
        self.model_name = self.config.get("model_name", "gemini-2.0-flash")
        self.temperature = self.config.get("temperature", 0.7)
        self.max_output_tokens = self.config.get("max_output_tokens", 512)
        api_key = self.config.get("api_key", "")

        # Initialize the Gemini client
        try:
            self.client = genai.Client(api_key=api_key)
            self.logger.info(
                f"Analyst AI initialized with model: {self.model_name}",
                extra={"event_type": "ANALYST_INIT_SUCCESS"}
            )
        except Exception as e:
            self.logger.error(
                f"Failed to initialize Gemini client for Analyst: {e}",
                extra={"event_type": "ANALYST_INIT_ERROR"}
            )
            self.client = None

    def _build_prompt(self, event: dict, match_state: dict, historical_context: list) -> str:
        """Builds the full commentary prompt from event data, state, and RAG context."""
        
        # Format ball details
        ball_data = event.get("ball_data", {})
        ball_lines = []
        if ball_data.get("batsman"):
            ball_lines.append(f"- Batsman: {ball_data['batsman']}")
        if ball_data.get("bowler"):
            ball_lines.append(f"- Bowler: {ball_data['bowler']}")
        if "runs" in ball_data:
            ball_lines.append(f"- Runs: {ball_data['runs']}")
        if ball_data.get("is_wicket"):
            ball_lines.append("- WICKET!")
        if ball_data.get("is_boundary"):
            ball_lines.append(f"- BOUNDARY ({ball_data.get('runs', 0)} runs)")
        if ball_data.get("commentary"):
            ball_lines.append(f"- Description: {ball_data['commentary']}")
        
        ball_details = "\n".join(ball_lines) if ball_lines else "No detailed ball data available."
        
        # Format historical context
        if historical_context:
            context_str = "\n".join([f"- {doc}" for doc in historical_context[:3]])
        else:
            context_str = "No similar historical situations found."

        return self.COMMENTARY_PROMPT.format(
            score=match_state.get("score", 0),
            wickets=match_state.get("wickets", 0),
            overs=match_state.get("overs", 0.0),
            run_rate=match_state.get("run_rate", 0.0),
            required_run_rate=match_state.get("required_run_rate", 0.0),
            partnership_runs=match_state.get("partnership_runs", 0),
            event_type=event.get("event_type", "unknown"),
            ball_details=ball_details,
            historical_context=context_str
        )

    def _fallback_commentary(self, event: dict, match_state: dict) -> str:
        """Generates template-based commentary when the AI is unavailable."""
        self.logger.info(
            "Using fallback template commentary.",
            extra={"event_type": "ANALYST_FALLBACK"}
        )
        
        event_type = event.get("event_type", "default")
        template = self.FALLBACK_TEMPLATES.get(event_type, self.FALLBACK_TEMPLATES["default"])
        
        ball_data = event.get("ball_data", {})
        
        try:
            return template.format(
                score=match_state.get("score", 0),
                wickets=match_state.get("wickets", 0),
                overs=match_state.get("overs", 0.0),
                run_rate=match_state.get("run_rate", 0.0),
                required_run_rate=match_state.get("required_run_rate", 0.0),
                partnership_runs=match_state.get("partnership_runs", 0),
                batsman=ball_data.get("batsman", "The batsman"),
                bowler=ball_data.get("bowler", "the bowler")
            )
        except KeyError:
            return self.FALLBACK_TEMPLATES["default"].format(
                score=match_state.get("score", 0),
                wickets=match_state.get("wickets", 0),
                overs=match_state.get("overs", 0.0),
                run_rate=match_state.get("run_rate", 0.0),
                required_run_rate=match_state.get("required_run_rate", 0.0),
                partnership_runs=match_state.get("partnership_runs", 0),
                batsman="The batsman",
                bowler="the bowler"
            )

    def analyze(self, event: dict, match_state: dict, historical_context: list = None) -> dict:
        """
        Main entry point. Generates narrative commentary for a match event.
        
        Args:
            event: Event dict from EventDetector (contains event_type, ball_data, etc.)
            match_state: Current match state dict from MatchStateEngine
            historical_context: List of relevant historical documents from CricketRAG
            
        Returns:
            dict with 'commentary', 'event_type', 'source' (ai/fallback), 'latency_ms'
        """
        if historical_context is None:
            historical_context = []
            
        event_type = event.get("event_type", "unknown")
        
        result = {
            "commentary": "",
            "event_type": event_type,
            "source": "fallback",
            "latency_ms": 0
        }
        
        # Try AI-powered commentary first
        if self.client:
            try:
                prompt = self._build_prompt(event, match_state, historical_context)
                start_time = time.time()
                
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config={
                        "temperature": self.temperature,
                        "max_output_tokens": self.max_output_tokens
                    }
                )
                
                latency_ms = int((time.time() - start_time) * 1000)
                result["latency_ms"] = latency_ms
                
                if response and response.text:
                    commentary = response.text.strip()
                    result["commentary"] = commentary
                    result["source"] = "ai"
                    
                    self.logger.info(
                        f"AI commentary generated for '{event_type}'. Latency: {latency_ms}ms. Length: {len(commentary)} chars",
                        extra={"event_type": "ANALYST_AI_SUCCESS"}
                    )
                    return result
                else:
                    self.logger.warning(
                        f"Empty AI response for '{event_type}'. Latency: {latency_ms}ms",
                        extra={"event_type": "ANALYST_AI_EMPTY"}
                    )
                    
            except Exception as e:
                self.logger.error(
                    f"Gemini API call failed for analyst: {e}",
                    extra={"event_type": "ANALYST_AI_ERROR"}
                )
        
        # Fallback to template-based commentary
        start_time = time.time()
        result["commentary"] = self._fallback_commentary(event, match_state)
        result["latency_ms"] = int((time.time() - start_time) * 1000)
        
        return result
