# Gold News Bias Bot

## Get the daily report on your phone (recommended — no local setup needed)

1. **Install the ntfy app** on your phone — free, available on Google Play
   and the App Store (search "ntfy"). No account/signup required.
2. In the app, **subscribe to a topic** — pick something random and hard
   to guess (topics are public by name), e.g. `raouf-gold-bias-x7q2`.
3. **Create a free GitHub account** if you don't have one, then create a
   new repository and upload all the files in this folder to it
   (`gold_news_bias_bot.py`, `README.md`, and the `.github/workflows/`
   folder — keep that folder structure exactly as-is).
4. In your repo: **Settings → Secrets and variables → Actions → New
   repository secret**. Name it `NTFY_TOPIC`, value = the topic you
   picked in step 2.
5. Go to the **Actions** tab of your repo → you'll see "Daily Gold News
   Bias" → click it → **Run workflow** to test it immediately. Within
   ~30 seconds you should get a push notification on your phone.
6. That's it — it now runs automatically every day at 08:00 UTC and
   pushes the report straight to your phone. Edit the `cron` line in
   `.github/workflows/daily-gold-bias.yml` if you want a different time
   (cron times are in UTC).

This is completely free (GitHub Actions free tier covers this easily,
ntfy is free) and needs nothing running on your phone in the background.

## Alternative: run it locally on your phone (Android, via Termux)
If you'd rather keep everything on-device: install **Termux** from
F-Droid, then inside Termux run `pkg install python`, `pip install
feedparser requests`, and run the script directly. Use **Termux:Boot**
or a cron-like scheduler (e.g. `termux-job-scheduler`) to automate it.
This is more fiddly than the GitHub+ntfy route above, so only go this
way if you specifically don't want cloud involved.

## Setup (running it on a computer instead)
```
pip install feedparser requests
python3 gold_news_bias_bot.py
```
Run it once daily (cron / Task Scheduler) so the 1-week and 1-month
readings become meaningful — day 1 only gives you a 1-day reading.
Results get saved to `gold_bias_history.json` next to the script.

## Adding more sources
Financial Juice has no public RSS feed. If you get access to a news API
(NewsAPI, Benzinga, RavenPack, etc.), add it to the `FEEDS` list in the
script with the same `{"name": ..., "url": ...}` shape.

---

## How XAU/USD typically reacts to news — quick reference

**Bullish drivers (gold up):**
- Escalating geopolitical conflict, war, terror attacks, sanctions → safe-haven bid
- Dovish Fed / rate cuts / rate-cut expectations rising
- Falling real yields (10Y TIPS) and a weakening DXY
- Rising inflation without matching rate hikes (negative real rates)
- Banking/financial stress, recession fears
- Central bank gold buying, ETF inflows

**Bearish drivers (gold down):**
- De-escalation, ceasefires, peace deals → risk-on, safe-haven unwind
- Hawkish Fed / rate hikes / "higher for longer" rhetoric
- Rising real yields and a strengthening DXY
- Strong labor market or GDP data (reduces rate-cut odds)
- Broad risk-on rallies in equities pulling flows out of gold

**Important nuance:** gold doesn't always spike on every crisis headline.
The first move on a shock headline is often a fast spike (stop hunt), which
can reverse within minutes if the market decides the news doesn't change
the Fed path. The *follow-through* over the next few hours/days is what
tells you whether it's a real regime shift or just noise.

## What to watch on the chart around a news event

1. **Reaction candle** — a long wick with a quick reversal usually means
   liquidity grab, not a real trend change. A strong close near the high/low
   of the candle suggests conviction.
2. **DXY correlation** — gold and DXY are usually inversely correlated.
   If gold rallies on a headline but DXY isn't falling, be suspicious of
   the move's durability.
3. **10Y yields / real yields** — a genuine gold trend typically has yields
   moving the opposite direction. If yields aren't confirming, treat the
   gold move as headline noise.
4. **Key session levels** — Asian session range, London open, NY session
   open/close. News during low-liquidity hours (Asian session) tends to
   produce exaggerated, less reliable moves.
5. **Prior structure** — is the headline pushing gold into a known
   support/resistance or a fresh high/low? Reactions at those levels
   carry more weight than moves in the middle of a range.
6. **Volume/momentum follow-through** — does price continue in the
   direction of the initial spike over the next 1-4 hours, or does it
   fully retrace? Retracement back inside the pre-news range is a strong
   signal the move was noise.
7. **Multiple confirming headlines vs. one-off** — a single sensational
   headline is often faded; a cluster of related headlines (e.g. several
   escalation stories over a day) is more likely to sustain a trend, which
   is exactly what the 1W/1M rolling score in this bot is designed to catch.

## Suggested workflow
1. Run the bot each morning — check the 1D score for overnight news risk.
2. Check the 1W trend — is bullish/bearish news flow accelerating or fading?
3. Before entering a trade, cross-check the bot's bias against DXY
   direction and the 10Y yield — if they disagree, lower confidence.
4. Use the chart checklist above to time entries around the news, rather
   than trading the headline itself.
