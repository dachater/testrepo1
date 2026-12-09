# Weather Agent: your first AI agent

A tiny agent that answers questions like *"Should I take a coat in Edinburgh today?"* by looking up the **live** weather. It is about 200 lines of Python, most of them comments, and everything is metric (°C, km/h, mm).

Part of the **Agents track** of the Claude AI DIY Training School.

## What you'll learn

- What makes a program an "agent": Claude decides **which tool to use and when**, and your code runs it.
- The **agent loop**: ask → Claude requests a tool → you run it → send the result back → repeat until Claude answers.
- How to describe a tool so Claude can use it (a name, a description and an input schema).
- How to hand errors back to Claude so it can recover (try asking about a city that doesn't exist).

## The files

| File | What it is |
|---|---|
| `weather_agent.py` | The agent. Read it top to bottom: tool, tool description, loop. |
| `requirements.txt` | The one library it needs (`anthropic`). |
| `run_mac.command` | Double-click on a Mac to set up and start the agent. |
| `run_windows.bat` | Double-click on Windows to set up and start the agent. |

## Before you start

1. **Python 3.10 or newer.** If you don't have it, install it from [python.org/downloads](https://www.python.org/downloads/).
2. **A Claude API key.** The API is billed separately from your claude.ai plan, through the Claude Console.
   - Sign in at [platform.claude.com](https://platform.claude.com), add a little credit under Billing, then go to **Settings → API keys** and create a key.
   - Keep it secret. The agent will ask for it on first run and can save it in `api_key.txt`, which git ignores so it never gets uploaded.
   - (Already use the `ant` command-line tool? `ant auth login` signs you in with your browser instead, and the agent picks that up automatically.)

The weather comes from [Open-Meteo](https://open-meteo.com), which is free and needs no key.

## Run it

### Option A: ask Claude in the Desktop app (no typing commands)

1. In the Claude Desktop app, open the **Code** tab and choose this repository's folder.
2. Say: *"Set up and run the weather agent in agents/weather-agent. Ask it whether I need a coat in Edinburgh today."*
3. Claude will create the Python environment, install the library and run
   `python weather_agent.py "Do I need a coat in Edinburgh today?"` for you.
   The agent finds your key automatically if you saved it as `ANTHROPIC_API_KEY` in your Local environment's **Environment variables**, as the course shows. Otherwise, paste it into a file called `api_key.txt` in this folder first (one line, nothing else).

### Option B: double-click

- **Mac:** in Finder, double-click `run_mac.command`. (If macOS says it can't be opened, right-click it → **Open** → **Open**.)
- **Windows:** in File Explorer, double-click `run_windows.bat`.

The first run takes about a minute to set up. Then type questions and press Enter; type `quit` to stop.

## What you'll see

```
You: Should I take a coat in Edinburgh today?
  [step 1] Claude calls get_weather({"city": "Edinburgh"})
  [step 1] tool returned: {"place": "Edinburgh, United Kingdom", "conditions": "light rain", "temperature_c": 4.2, ...

Agent: Yes, take a coat. It's 4 °C (feels like 1 °C) with light rain and a 21 km/h wind.
```

The `[step]` lines are the agent loop made visible. Claude chose to call the tool; the Python code ran it; Claude wrote the answer from the result. Ask *"Which is warmer right now, Rome or Madrid?"* and watch it call the tool twice in one step.

## How the loop works

In `ask_agent()`:

1. Send the conversation, the system prompt and the tool list to Claude (`client.messages.create`).
2. If `stop_reason` is `"tool_use"`, Claude wants a tool. Run each requested tool, put the results in `tool_result` blocks, add them to the conversation and go round again.
3. Anything else means Claude has finished, so return its text.
4. `MAX_STEPS` stops a runaway loop.

The agent uses **Claude Haiku 5.5** (`MODEL` at the top of the file), Anthropic's fastest and lowest-cost model, which is plenty for a simple weather lookup. `effort: "low"` tells it this is a simple job. Try swapping in `claude-sonnet-5-5` or `claude-opus-5-5` and compare the answers. They are slower and cost more per question.

If Claude ever declines a request for safety reasons, `stop_reason` is `"refusal"` and the agent says it can't help.

## Try it yourself

1. **Change its personality.** Edit `SYSTEM_PROMPT` so it answers like a cheerful ski instructor, or only in haiku.
2. **Add a second tool.** Write `get_forecast(city, days)` using Open-Meteo's `daily=temperature_2m_max,temperature_2m_min,precipitation_sum` and add it to `TOOLS` and `run_tool()`. Then ask *"Will it rain in Paris this weekend?"*
3. **Break it on purpose.** Set `MAX_STEPS = 1` and ask about two cities. What happens, and why?

Stuck? Ask Claude in the Desktop app: *"Explain what ask_agent() does in agents/weather-agent/weather_agent.py, line by line."*

## Going further

This exercise writes the loop by hand so you can see it. In real projects you can let the SDK's **tool runner** drive the loop for you, or use **Claude Managed Agents**, where Anthropic runs the loop and hosts the tools. See the [tool use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview).
