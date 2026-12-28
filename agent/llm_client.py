
import os

import requests


OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
).rstrip("/")

OLLAMA_URL = f"{OLLAMA_BASE_URL}/api/generate"

MODEL_NAME = os.getenv(
    "OLLAMA_MODEL",
    "qwen2.5:1.5b",
)

REQUEST_TIMEOUT = 120


def generate_response(prompt):
    """
    Send a prompt to the local Ollama model
    and return its generated response.
    """

    # Validate prompt before making an HTTP request.
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError(
            "Prompt must be a non-empty string."
        )

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        result = response.json()

        if not isinstance(result, dict):
            raise ValueError(
                "Ollama response must be a JSON object."
            )

        generated_response = result.get("response")

        if (
            not isinstance(generated_response, str)
            or not generated_response.strip()
        ):
            raise ValueError(
                "Ollama response must contain a non-empty string."
            )

        return generated_response

    except requests.RequestException as error:
        raise RuntimeError(
            f"Unable to communicate with Ollama: {error}"
        ) from error

    except (ValueError, KeyError) as error:
        raise RuntimeError(
            f"Invalid response received from Ollama: {error}"
        ) from error
