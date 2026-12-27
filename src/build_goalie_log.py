import json
from pathlib import Path

import pandas as pd

rows = []
for file in sorted(Path("log/raw").glob("goalies_*.json")):
    saved_at = file.stem.replace("goalies_", "")
    games = json.loads(file.read_text(encoding="utf-8"))
    for g in games:
        for side in ["away", "home"]:
            rows.append({
                "saved_at": saved_at,
                "game_date": g["date"],
                "start_utc": g["dateGmt"],
                "side": side,
                "team": g[f"{side}TeamAbbreviation"],
                "goalie": g[f"{side}GoalieName"],
                "status": g[f"{side}NewsStrengthName"],
                "news_at": g[f"{side}NewsCreatedAt"],
            })

table = pd.DataFrame(rows)
table["saved_at"] = pd.to_datetime(table["saved_at"], format="%Y-%m-%d_%H%M").dt.tz_localize("America/Toronto")
table["start_utc"] = pd.to_datetime(table["start_utc"], utc=True)
table["news_at"] = pd.to_datetime(table["news_at"], utc=True)
table["status"] = table["status"].fillna("No news")
table["before_start"] = table["saved_at"] < table["start_utc"]

table.to_csv("log/goalies.csv", index=False)
print(len(table), "rows from", table["saved_at"].nunique(), "snapshots")
print(table[["saved_at", "team", "goalie", "status", "before_start"]])