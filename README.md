# NHL win probability vs. the betting market

Beating the betting market with public data is a lot harder than beating a coin flip, and this project measures exactly how much harder.

I built a logistic regression model to predict the winners of NHL games, using game data from MoneyPuck and the NHL API. Trained on the 2019-20 to 2023-24 seasons and scored on 2024-25, it improved log loss from 0.6870 (a home-ice-only baseline) to 0.6631.

Tested against sportsbook lines from The Odds API, the market beat my model: log loss of 0.6608 for the 9 am line and 0.6585 for the closing line. On 1,307 games from 2025-26 (prices only, no outcomes used), Kalshi's odds differed from the sportsbooks' implied odds by only 0.6 percentage points on average.

The only feature that added anything beyond the 9 am market price was the back-to-back flag. It is still an unproven lead: +4.0% walk-forward ROI, with a 95% confidence interval of −1.1% to +9.6%.

## How it works

### Stage 1: the model ([`stage-1.ipynb`](notebooks/stage-1.ipynb))

**Question:** How much can a few public team-strength and schedule features improve on home ice alone?

**What I did:** I built one row per game by combining MoneyPuck game data with NHL API results. MoneyPuck reports shootouts as ties, so I took winners from the NHL's official final scores. I then added features in blocks, judging each block by whether it lowered 2024-25 validation log loss compared with the model before it:

- **Back-to-backs:** A flag for each team if it played the day before (one for the home team, one for the away team).
- **5v5 xG share:** Expected goals for ÷ (expected goals for + against) at 5-on-5 over the team's previous 20 games. Tonight's game is never included.
- **Elo (K = 10):** Every team starts at 1500. After each game a rating moves by K × (result − expected result), so by at most about 10 points. Home ice is worth 23 rating points, set from the training home win rate. Each summer, ratings are pulled one-third of the way back to 1500. K was tuned on the training seasons only, and each game's ratings are saved *before* that game's update.
- **Goalie quality (shrunk GSAx, k = 10,000):** For the starting goalie, goals saved above expected (expected goals faced − goals allowed) per 100 shots over the goalie's history since 2015-16: 100 × prior GSAx / (prior shots + 10,000). The 10,000 pulls every goalie toward league average, as if each had faced 10,000 extra average shots. k was tuned on the training seasons the same way as Elo's K.

**Result:**

| Model | Train log loss (2019-20 to 2023-24) | Validation log loss (2024-25) |
|---|---|---|
| Coin flip | 0.6931 | 0.6931 |
| Home ice only | 0.6909 | 0.6870 |
| + back-to-backs | 0.6889 | 0.6839 |
| + 5v5 xG share | 0.6695 | 0.6686 |
| + Elo | 0.6581 | 0.6632 |
| + goalie quality | 0.6580 | 0.6631 |

xG share and Elo did most of the work. Goalie quality added almost nothing (coefficient p = 0.17), because Elo and xG share already reflect each team's usual starter.

### Stage 2: the sportsbook market ([`stage-2.ipynb`](notebooks/stage-2.ipynb))

**Question:** Does the model, or any single feature in it, know something the betting market doesn't?

**What I did:** I downloaded 9 am ET and closing (5 minutes before scheduled puck drop) moneyline snapshots from The Odds API for 2020-21 onward, 5,308 files in all. For each game I removed each bookmaker's margin and took the median across books as the market's fair probability. I then ran two tests:

1. **Market plus one feature:** `home_win ~ logit(market probability) + feature`, one feature at a time. If a feature is significant on top of the market price, the market is not fully pricing it.
2. **Walk-forward betting simulation:** Each season, fit the market-plus-back-to-back model on the earlier seasons, then bet the next season at the 9 am median price whenever the model disagreed with the market.

**Result:** Both market lines beat my model on 2024-25: log loss 0.6608 at 9 am and 0.6585 at close, against 0.6631 for the model.

| Feature added to the market price | p-value, 9 am line | p-value, closing line |
|---|---|---|
| Home team on back-to-back | 0.049 | 0.094 |
| Away team on back-to-back | 0.026 | 0.061 |
| 5v5 xG share diff | 0.25 | 0.48 |
| Elo diff | 0.42 | 0.52 |
| Goalie quality diff | 0.63 | 0.96 |

The three team-strength features weren't significant, so the market already prices them in. Only the back-to-back flags survived (p < 0.1 on both lines). Even so, in a paired bootstrap, market plus back-to-backs beat the raw 9 am line in 81% of resamples, but the 95% interval still crossed zero.

| Walk-forward season | Bets | ROI | 95% CI |
|---|---|---|---|
| 2021-22 | 375 | +5.3% | −4.4% to +15.0% |
| 2022-23 | 307 | +2.0% | −9.2% to +13.6% |
| 2023-24 | 278 | −1.3% | −12.8% to +9.8% |
| 2024-25 | 310 | +9.2% | −1.4% to +19.1% |
| **Pooled** | **1,270** | **+4.0%** | **−1.1% to +9.6%** |

ROI was positive in three of four seasons, but the pooled interval crosses zero, so I can't be confident the back-to-back effect beats the market reliably.

### Stage 3: Kalshi ([`stage-3.ipynb`](notebooks/stage-3.ipynb))

**Question:** Is Kalshi's prediction market priced any differently from the sportsbooks?

**What I did:** I downloaded Kalshi's NHL game-winner markets as 1-minute price bars from 8:45 am ET to puck drop, matched them to NHL game IDs, and compared Kalshi's prices with the sportsbook consensus at 9 am and at close. This uses prices only, no game outcomes, so the held-out 2025-26 season stays untouched as a test set.

**Result:** Across 1,307 games from 2025-26, Kalshi closely tracks the books.

| | 9 am | Close |
|---|---|---|
| Mean gap, Kalshi mid-price vs. sportsbook consensus | 0.62 pts | 0.58 pts |
| Kalshi median bid-ask spread | 1¢ | 1¢ |
| Games with a positive-value bet after Kalshi's fee | 0.4% | 0.2% |
| Games with more than 1 pt of value after the fee | 0% | 0% |

## Data

| Source | What I used | Seasons | How to get it |
|---|---|---|---|
| [MoneyPuck](https://moneypuck.com/data.htm) | Team game-by-game stats (5v5 xG) and shot-level data (goalie GSAx) | Games 2008-09 on; shots 2015-16 to 2025-26 | Free download from moneypuck.com/data.htm, saved as `data/games.csv` and `data/shots/shots_YYYY.zip` |
| NHL API (`api-web.nhle.com`) | Official final scores (shootouts included), home and away teams, neutral sites, start times | 2018-19 to 2025-26 | Downloaded by `stage-1.ipynb` section 3 to `data/nhl_results.csv` |
| [The Odds API](https://the-odds-api.com) | Historical moneylines from US sportsbooks, 9 am ET and closing snapshots | 2020-21 to 2025-26 | Paid key; downloaded by `stage-2.ipynb` to `data/odds_raw/` |
| [Kalshi](https://kalshi.com) | NHL game-winner markets, 1-minute price bars | 2025-26 | Public market-data API, no key; downloaded by `stage-3.ipynb` to `data/kalshi_raw/` |

None of `data/` is in git. MoneyPuck's game file alone is about 129 MB, well over GitHub's 100 MB limit. Every raw API response is saved to disk before it's parsed, so a parsing bug costs a rerun, not another round of paid credits.

**Seasons:** I trained on 2019-20 to 2023-24 (2018-19 is a warm-up season for the rolling stats and Elo) and validated on 2024-25. The 2025-26 season is held out: no test that uses outcomes touches it until the final betting rule is locked in.

## Method choices

- **No look-ahead.** Every feature uses only games played before tonight. Rolling windows are shifted back one game, Elo ratings are saved before each game's update, and every loop that runs through games in order is sorted by date first (the next section explains how I learned that one).
- **The outcome includes overtime and shootouts.** `home_win` comes from the NHL's final scores, which is how moneylines settle.
- **Features went in by block, not by p-value.** Each block had to lower validation log loss and carry a coefficient whose sign made hockey sense.
- **Tuning used the training seasons only.** I picked Elo's K and the goalie shrinkage k without looking at 2024-25.
- **Log loss, not hit rate.** A model that picks the home team every night is already right about 53% of the time. Log loss rewards good probabilities, and a betting price is a probability.
- **The market is the real benchmark.** Beating a coin flip is easy. The real question is whether a feature adds anything to the price the market has already set.

## What didn't work, and what I caught

- **Goalie quality.** On its own, shrunk GSAx beats home ice by 0.0026, but about 90% of that overlaps with Elo and xG share. Added on top of them, it moved validation log loss from 0.6632 to 0.6631.
- **A look-ahead bug in my own Elo.** `nhl_results.csv` is stored team by team, not by date, so my first Elo loop was quietly using future games. Sorting by date moved validation log loss from 0.6628 to 0.6632.
- **Data problems, found and fixed:**
  - MoneyPuck records shootouts as ties (2,179 games), so winners come from the NHL API.
  - Arizona's home games from 2011-12 to 2013-14 are labelled as away games. They fall outside the training window.
  - MoneyPuck changed four team codes in 2021-22 (L.A → LAK and so on), so I mapped the old codes to the new ones. Utah inherits Arizona's history.
  - The Feb 11, 2020 STL at ANA game was abandoned after Jay Bouwmeester's cardiac arrest and replayed in March. MoneyPuck holds the partial game and the NHL holds the replay, so the outcome uses the replay and the partial game's stats stay out of the rolling features.
  - pandas 3 stores times in microseconds, so `// 10**9` produced 1970 timestamps and empty Kalshi downloads.
- **Kalshi isn't softer than the books.** I expected a newer exchange to lag behind the sportsbooks, but it doesn't.

## Limitations and next steps

**Limitations:**

- **One validation season.** The model-versus-market comparison rests on 2024-25 alone, about 1,300 games.
- **Median prices aren't prices you can actually bet.** The simulation bets at the median fair price across books, with no margin or fees. A real bet costs more.
- **The back-to-back effect was found and tested on the same seasons.** That makes the +4.0% an in-sample estimate, and the effect is fading: the away back-to-back coefficient fell from 0.64 in the fit used for 2021-22 to 0.25 in the fit used for 2024-25.
- **No lineup information.** The model doesn't know tonight's starting goalie, injuries or scratches. The market does.

**Next steps:**

- Test a back-to-back betting rule, fixed in advance, on the held-out 2025-26 season at Kalshi's real prices and fees.
- Log 9 am injury lists and projected starters from here on, so lineup features can finally be tested.

## Credits

- Game and shot data from [MoneyPuck.com](https://moneypuck.com), used under its free non-commercial terms.
- Official results from the NHL's public API.
- Historical odds from [The Odds API](https://the-odds-api.com).
- Market prices from [Kalshi](https://kalshi.com)'s public API.

## Reproducing it

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/dsaka90/nhl-prediction.git
cd nhl-prediction
uv sync
```

1. Download MoneyPuck's team game-by-game file to `data/games.csv` and its shot files to `data/shots/`.
2. Create a `.env` file with `ODDS_API_KEY=your_key`. The full odds download is 5,308 snapshots at 10 credits each, about 53,000 credits.
3. Run the notebooks in order: `stage-1` → `stage-2` → `stage-3`. Each one saves files the next one reads, including `data/features.csv` and `data/odds_parsed.csv`.

Every API call is switched off by default, so Restart → Run All never re-downloads anything. Turn them on for a first run:

| Notebook | Switches |
|---|---|
| `stage-1` | `download_results` |
| `stage-2` | `call_test`, `call_api`, `call_hist`, `call_all` |
| `stage-3` | `call_markets`, `call_candles` |