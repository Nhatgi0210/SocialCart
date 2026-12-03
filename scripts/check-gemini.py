"""Check Gemini model metadata, then optionally make a synthetic JSON smoke call."""
import argparse
import json
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from shared.config import settings  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Make one tiny synthetic JSON generation request")
    args = parser.parse_args()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY is missing")
        return 2
    if not settings.gemini_model:
        print("GEMINI_MODEL is missing")
        return 2
    model = settings.gemini_model.removeprefix("models/").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model):
        print("GEMINI_MODEL has an invalid format")
        return 2

    base = f"https://generativelanguage.googleapis.com/v1beta/models/{model}"
    headers = {"x-goog-api-key": settings.gemini_api_key}
    with httpx.Client(timeout=15, trust_env=False) as client:
        metadata_response = client.get(base, headers=headers)
        if not metadata_response.is_success:
            print(f"Model metadata request failed: HTTP {metadata_response.status_code}")
            return 1
        metadata = metadata_response.json()
        methods = metadata.get("supportedGenerationMethods", [])
        if "generateContent" not in methods:
            print(f"Model {metadata.get('name', model)} does not advertise generateContent")
            return 1
        print(f"Model metadata: PASS ({metadata.get('name', model)} supports generateContent)")
        if not args.smoke:
            return 0

        body = {
            "contents": [{"parts": [{"text": "Return JSON with ok set to true."}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseJsonSchema": {"type": "object", "properties": {"ok": {"type": "boolean"}},
                                       "required": ["ok"]},
                "maxOutputTokens": 32,
            },
        }
        response = client.post(base + ":generateContent", json=body, headers=headers)
    if not response.is_success:
        payload = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        message = str(payload.get("error", {}).get("message", ""))
        if "free tier is not available" in message.casefold() or "project unavailable" in message.casefold():
            print(f"Structured generation: BLOCKED (HTTP {response.status_code}; project billing/tier is unavailable)")
        else:
            print(f"Structured generation: BLOCKED (HTTP {response.status_code}; check API key permissions and billing)")
        return 1
    try:
        output = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(output)
    except (KeyError, IndexError, TypeError, ValueError):
        print("Structured generation: FAIL (response did not contain valid JSON)")
        return 1
    if parsed != {"ok": True}:
        print("Structured generation: FAIL (response did not match the smoke schema)")
        return 1
    print("Structured generation: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
