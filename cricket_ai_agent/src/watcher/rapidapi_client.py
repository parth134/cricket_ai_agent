import requests
import time
from urllib.parse import urlparse

class RapidAPIClient:
    def __init__(self, api_key: str, host: str, logger):
        self.api_key = api_key
        self.host = host
        self.logger = logger
        self.headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.host
        }

    def fetch_data(self, endpoint_url: str, params: dict = None, retries: int = 3, backoff_factor: float = 1.0) -> dict:
        """
        Fetches data from the RapidAPI endpoint with retries and latency tracking.
        """
        if params is None:
            params = {}

        for attempt in range(retries):
            try:
                start_time = time.time()
                response = requests.get(endpoint_url, headers=self.headers, params=params, timeout=10)
                latency_ms = int((time.time() - start_time) * 1000)

                response.raise_for_status()  # Check for HTTP errors
                
                # Log success
                self.logger.info(
                    f"API Request to {urlparse(endpoint_url).path} | Latency: {latency_ms}ms | Status: {response.status_code}",
                    extra={"event_type": "API_POLL_SUCCESS"}
                )
                
                return response.json()

            except requests.exceptions.RequestException as e:
                self.logger.warning(
                    f"API Request failed (Attempt {attempt + 1}/{retries}): {e}",
                    extra={"event_type": "API_POLL_ERROR"}
                )
                if attempt < retries - 1:
                    time.sleep(backoff_factor * (2 ** attempt))  # Exponential backoff
                else:
                    self.logger.error(
                        f"All API retries exhausted for {endpoint_url}.",
                        extra={"event_type": "API_POLL_FAILED"}
                    )
                    return None
