import os
import re
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL", "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")


def clean_response(text: str) -> str:
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[-1]

    if "<think>" in text:
        raise ValueError("Incomplete reasoning response")

    return text.strip()


def generate_response(
    prompt: str,
    system_prompt: str = "",
    json_mode: bool = False
) -> str:

    payload = {
        "model": OLLAMA_MODEL,
        "system": system_prompt,
        "prompt": f"/no_think\n{prompt}",
        "stream": False,
        "think": False,
        "options": {
            "temperature": 0,
            "num_predict": 2048
        }
    }

    if json_mode:
        payload["format"] = {
            "type": "object",
            "properties": {
                "supported": {
                    "type": "boolean"
                },
                "answer": {
                    "type": "string"
                },
                "source_ids": {
                    "type": "array",
                    "items": {
                        "type": "integer"
                    }
                }
            },
            "required": [
                "supported",
                "answer",
                "source_ids"
            ],
            "additionalProperties": False
        }

    try:
        response = httpx.post(
            f"{OLLAMA_BASE_URL.rstrip('/')}/api/generate",
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        data = response.json()

        if data.get("done_reason") == "length":
            raise ValueError("Model response was truncated")

        result = clean_response(data.get("response", ""))

        if not result:
            raise ValueError("Empty model response")

        return result

    except httpx.TimeoutException as exc:
        raise RuntimeError("Ollama request timed out") from exc

    except httpx.HTTPError as exc:
        raise RuntimeError("Ollama request failed") from exc


if __name__ == "__main__":
    result = generate_response(
        "Reply with only the word READY."
    )

    print("Model:", OLLAMA_MODEL)
    print("Response:", result)