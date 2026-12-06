# Weather Data Fetching (Guangzhou / General)

How to fetch and process weather data efficiently for cron job reports.

## Recommended Approach: `execute_code`

For weather data fetching + processing, **use `execute_code`** (not chained `terminal()` calls with inline Python). This avoids all cross-environment path issues (git-bash vs Windows Python).

```python
from hermes_tools import terminal
import json

# Step 1: Fetch weather data via curl in git-bash
result = terminal("curl -s wttr.in/Guangzhou?format=j1")
data = json.loads(result["output"])

# Step 2: Extract fields
w = data["weather"][0]
cc = data["current_condition"][0]
print(f"Avg: {w['avgtempC']}°C, Max: {w['maxtempC']}°C, Min: {w['mintempC']}°C")

# Step 3: Print hourly breakdown
for h in w["hourly"]:
    t = int(h["time"])
    print(f"{t//100:02d}:00  {h['tempC']}°C  rain:{h['chanceofrain']}%  {h['weatherDesc'][0]['value']}")
```

## wttr.in API Reference

| Endpoint | Description |
|----------|-------------|
| `wttr.in/Guangzhou?format=j1` | Full JSON forecast (current + 3-day + hourly + astronomy) |
| `wttr.in/Guangzhou?format=%C+%t+%h+%w` | Custom plain text format (conditions, temp, humidity, wind) |
| `wttr.in/Guangzhou` | Rich terminal output (not useful for parsing) |

Key fields in the JSON:
- `data["current_condition"][0]` — real-time conditions (temp_C, FeelsLikeC, humidity, cloudcover, winddir16Point, windspeedKmph, weatherDesc)
- `data["weather"][0]` — today's forecast (avgtempC, maxtempC, mintempC, hourly[], astronomy[])
- `data["weather"][0]["hourly"]` — array of 3-hour forecast blocks, each with `time` (HHmm as string), `tempC`, `FeelsLikeC`, `chanceofrain`, `cloudcover`, `weatherDesc`, `winddir16Point`, `windspeedKmph`
- `data["weather"][0]["astronomy"][0]` — sunrise, sunset, moonrise, moonset, moon_phase

## ⚠ Pitfalls on Windows

### `python3` vs `python`

**`python3` does not exist** on this Windows setup — only `python` (via `uv`). When writing inline Python in terminal(), always use `python`:

```bash
# DO:
python -c "print('hello')"

# DON'T:
python3 -c "print('hello')"
```

### git-bash /tmp/ vs Windows Python temp

**`/tmp/` in git-bash (MSYS) is a different directory from Windows Python's `tempfile.gettempdir()`.** Files written via `terminal()` at `/tmp/foo.json` are NOT visible to `python -c "open('/tmp/foo.json')"`.

**Fix:** Use `execute_code` with `from hermes_tools import terminal` — this runs everything in one unified context. OR if chaining terminal calls, save files under `$HOME/` (e.g. `~/weather.json`) which both git-bash and Windows Python can resolve.

```bash
# git-bash path (works in terminal):
/tmp/foo.json      # MSYS maps this to a cygwin temp dir
~/weather.json     # Resolves to C:\Users\Sun47\weather.json — works in both!

# Windows Python path (won't find /tmp/foo.json):
tempfile.gettempdir()  # → C:\Users\Sun47\AppData\Local\Temp
```
