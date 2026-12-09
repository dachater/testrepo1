"""
Weather Agent - a beginner's first AI agent.

An "agent" is just a loop:
  1. Send Claude your question, plus a list of tools it may use.
  2. If Claude asks to use a tool, run the tool and send the result back.
  3. Repeat until Claude gives a final answer.

This agent has one tool, get_weather, which looks up live weather from
Open-Meteo (free, no sign-up). All units are metric: °C, km/h, mm.
"""

import json
import os
import sys
import urllib.parse
import urllib.request
from getpass import getpass
from pathlib import Path

import anthropic

MODEL = "claude-opus-5-5"
MAX_STEPS = 10  # safety limit so the loop can never run forever

SYSTEM_PROMPT = (
    "You are a friendly weather assistant. Use the get_weather tool to look up "
    "real conditions; never guess. Always use metric units (°C, km/h, mm). "
    "Keep answers short and practical, e.g. whether to take a coat or umbrella."
)

# ---------------------------------------------------------------------------
# 1. The tool: an ordinary Python function...
# ---------------------------------------------------------------------------

WEATHER_CODES = {
    0: "clear sky", 1: "mainly clear", 2: "partly cloudy", 3: "overcast",
    45: "fog", 48: "freezing fog", 51: "light drizzle", 53: "drizzle",
    55: "heavy drizzle", 61: "light rain", 63: "rain", 65: "heavy rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 80: "rain showers",
    81: "heavy rain showers", 82: "violent rain showers", 95: "thunderstorm",
}


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=15) as response:
        return json.load(response)


def get_weather(city: str) -> dict:
    """Look up the current weather for a city. Returns metric values."""
    query = urllib.parse.urlencode({"name": city, "count": 1})
    places = fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?{query}")
    if not places.get("results"):
        raise ValueError(f"Could not find a place called '{city}'.")
    place = places["results"][0]

    query = urllib.parse.urlencode({
        "latitude": place["latitude"],
        "longitude": place["longitude"],
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,"
                   "precipitation,wind_speed_10m,weather_code",
        "timezone": "auto",
    })
    now = fetch_json(f"https://api.open-meteo.com/v1/forecast?{query}")["current"]
    return {
        "place": f"{place['name']}, {place.get('country', '')}".strip(", "),
        "local_time": now["time"],
        "conditions": WEATHER_CODES.get(now["weather_code"], "unknown"),
        "temperature_c": now["temperature_2m"],
        "feels_like_c": now["apparent_temperature"],
        "humidity_percent": now["relative_humidity_2m"],
        "precipitation_mm": now["precipitation"],
        "wind_km_h": now["wind_speed_10m"],
    }


# ---------------------------------------------------------------------------
# 2. ...plus a description, so Claude knows when and how to call it.
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a city: conditions, "
                       "temperature in °C, wind in km/h and rain in mm.",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name, e.g. 'Edinburgh'"},
            },
            "required": ["city"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]


def run_tool(name: str, tool_input: dict) -> tuple[str, bool]:
    """Run the tool Claude asked for. Returns (result_text, is_error)."""
    try:
        if name == "get_weather":
            return json.dumps(get_weather(**tool_input)), False
        return f"Unknown tool: {name}", True
    except Exception as error:  # tell Claude what went wrong so it can recover
        return f"Error: {error}", True


# ---------------------------------------------------------------------------
# 3. The agent loop.
# ---------------------------------------------------------------------------

def ask_agent(client: anthropic.Anthropic, question: str) -> str:
    messages = [{"role": "user", "content": question}]

    for step in range(1, MAX_STEPS + 1):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
            output_config={"effort": "low"},  # simple task, so keep it quick and cheap
            # If Claude declines a request for safety reasons, quietly retry it
            # on a suitable fallback model instead of just stopping.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        # Keep Claude's whole reply (including any tool requests) in the history.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "refusal":
            return "Sorry, I can't help with that one."
        if response.stop_reason != "tool_use":
            # No more tools wanted: this is the final answer.
            return "".join(b.text for b in response.content if b.type == "text")

        # Claude wants to use one or more tools. Run each and collect the results.
        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"  [step {step}] Claude calls {block.name}({json.dumps(block.input)})")
                text, is_error = run_tool(block.name, block.input)
                print(f"  [step {step}] tool returned: {text[:120]}")
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": text,
                    "is_error": is_error,
                })
        # Send all the results back together, then loop round again.
        messages.append({"role": "user", "content": results})

    return f"Stopped after {MAX_STEPS} steps without a final answer."


KEY_FILE = Path(__file__).with_name("api_key.txt")  # git ignores this file


def make_client() -> anthropic.Anthropic:
    """Find Claude API credentials, or ask for a key and offer to save it."""
    if os.environ.get("ANTHROPIC_API_KEY") or Path.home().joinpath(".config", "anthropic").exists():
        return anthropic.Anthropic()  # env variable or `ant auth login` sign-in
    if KEY_FILE.exists() and KEY_FILE.read_text().strip():
        return anthropic.Anthropic(api_key=KEY_FILE.read_text().strip())
    print("No Claude API key found.")
    print("Create one at https://platform.claude.com/settings/keys (see README).")
    key = getpass("Paste your API key (it stays hidden) and press Enter: ").strip()
    if not key:
        raise SystemExit("No key given, so stopping.")
    if input("Save it in api_key.txt so you aren't asked again? [y/N] ").strip().lower() == "y":
        KEY_FILE.write_text(key + "\n")
    return anthropic.Anthropic(api_key=key)


def main() -> None:
    client = make_client()
    # One-shot mode: python weather_agent.py "Do I need a coat in Oslo?"
    if len(sys.argv) > 1:
        print(ask_agent(client, " ".join(sys.argv[1:])))
        return
    print("\nWeather agent ready. Ask about the weather anywhere (or type 'quit').")
    print("Try: Should I take a coat in Edinburgh today?\n")
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"", "quit", "exit"}:
            break
        try:
            print(f"\nAgent: {ask_agent(client, question)}\n")
        except anthropic.AuthenticationError:
            raise SystemExit("That API key was not accepted. Check it and try again.")
        except anthropic.APIError as error:
            print(f"\nSomething went wrong talking to Claude: {error}\n")
    print("Bye!")


if __name__ == "__main__":
    main()
