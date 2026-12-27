import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

now = datetime.now(ZoneInfo("America/Toronto"))
today = now.strftime("%Y-%m-%d")

url = f"https://www.dailyfaceoff.com/starting-goalies/{today}"
headers = {"User-Agent": "goalie-logger/0.1 (personal research, one request a day)"}
response = requests.get(url, headers=headers, timeout=30)
response.raise_for_status()

start = '<script id="__NEXT_DATA__" type="application/json">'
text = response.text.split(start)[1].split("</script>")[0]
games = json.loads(text)["props"]["pageProps"]["data"]
games = [g for g in games if g["date"] == today]

folder = Path("log/raw")
folder.mkdir(parents=True, exist_ok=True)
stamp = now.strftime("%Y-%m-%d_%H%M")
(folder / f"goalies_{stamp}.json").write_text(json.dumps(games), encoding="utf-8")

print(stamp, "saved", len(games), "games")
for g in games:
    print(g["awayTeamAbbreviation"], g["awayGoalieName"], g["awayNewsStrengthName"],
          "@", g["homeTeamAbbreviation"], g["homeGoalieName"], g["homeNewsStrengthName"])