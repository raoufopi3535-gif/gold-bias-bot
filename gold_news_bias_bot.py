#!/usr/bin/env python3
"""
gold_news_bias_bot.py
======================
A self-hosted bot that scans financial/geopolitical news RSS feeds,
scores each headline for gold (XAU/USD) impact, and maintains a rolling
bias reading across 1-day / 1-week / 1-month windows.

HOW IT WORKS
------------
1. Pulls headlines from free RSS feeds (Yahoo Finance, MarketWatch,
   Investing.com, ForexLive, Kitco).
2. Scores each headline using a weighted keyword dictionary tuned to
   how gold actually trades (safe-haven flows, Fed policy, USD strength,
   real yields, risk sentiment).
3. Saves the day's aggregate score to a local JSON history file
   (gold_bias_history.json).
4. Computes bias over 1D / 1W / 1M by reading back through that history.
5. Prints a plain-English report you can read in 10 seconds.

SETUP
-----
    pip install feedparser requests

RUNNING IT DAILY (so 1W/1M bias actually means something)
-----------------------------------------------------------
- Linux/Mac: add a cron job, e.g.
    0 8 * * * /usr/bin/python3 /path/to/gold_news_bias_bot.py
- Windows: use Task Scheduler to run it once a day.
- Each run appends to gold_bias_history.json, so the more days you let
  it run, the more meaningful the 1W and 1M readings become. On day 1
  you'll only get a 1D reading.

NOTE ON SOURCES
----------------
"Financial Juice" doesn't expose a public RSS feed, so it's not included
by default. If you have access to a news API (NewsAPI, Benzinga, etc.)
or a Financial Juice export, add it to FEEDS below with the same
{name, url} format and the bot will pick it up automatically.
"""

import json
import os
import re
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import requests

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------

HISTORY_FILE = Path(__file__).parent / "gold_bias_history.json"

FEEDS = [
    {"name": "Yahoo Finance", "url": "https://finance.yahoo.com/news/rssindex"},
    {"name": "MarketWatch Top Stories", "url": "http://feeds.marketwatch.com/marketwatch/topstories/"},
    {"name": "Investing.com News", "url": "https://www.investing.com/rss/news_1.rss"},
    {"name": "ForexLive", "url": "https://www.forexlive.com/feed/news"},
    {"name": "Kitco News", "url": "https://www.kitco.com/rss/"},
]

# Weighted keyword dictionary. Positive = bullish for gold, negative = bearish.
# Weights roughly reflect how strongly each theme historically moves XAU/USD.
KEYWORDS = {
    # --- Safe-haven / geopolitical (strong bullish) ---
    "war": 3, "invasion": 3, "missile": 3, "airstrike": 3, "nuclear": 3,
    "sanctions": 2, "conflict": 2, "military strike": 3, "escalation": 2.5,
    "ceasefire collapse": 3, "terror attack": 3, "coup": 2.5,
    "geopolitical tension": 2.5, "hostage": 1.5,

    # --- De-escalation (bearish, risk-on) ---
    "ceasefire": -2, "peace deal": -2.5, "peace talks": -1.5,
    "de-escalation": -2, "truce": -1.5,

    # --- Fed / rates (dovish = bullish, hawkish = bearish) ---
    "rate cut": 2.5, "dovish": 2, "fed pause": 1.5, "pivot": 2,
    "rate hike": -2.5, "hawkish": -2, "higher for longer": -1.5,
    "yields surge": -2, "yields jump": -2, "real yields rise": -2,

    # --- Inflation / growth ---
    "inflation surge": 2, "hot cpi": 1.5, "recession fears": 2,
    "economic slowdown": 1.5, "banking crisis": 3, "bank collapse": 3,
    "cool cpi": -1, "strong jobs report": -2, "strong nfp": -2,
    "strong gdp": -1.5, "soft landing": -1,

    # --- USD strength ---
    "dollar surges": -2, "dollar rally": -1.5, "dollar weakens": 2,
    "dollar slides": 2, "dxy falls": 1.5, "dxy rises": -1.5,

    # --- Risk sentiment ---
    "stocks rally": -1, "risk-on": -1.5, "risk-off": 1.5,
    "flight to safety": 2.5, "safe haven demand": 2.5,
    "market selloff": 1.5, "stocks plunge": 1,

    # --- Gold-specific ---
    "central bank gold buying": 2, "gold reserves": 1, "record high gold": 1,
    "gold selloff": -1.5, "etf outflows": -1.5, "etf inflows": 1.5,
}

GOLD_RELEVANCE_FILTER = [
    "gold", "xau", "fed", "federal reserve", "inflation", "cpi", "rate",
    "dollar", "dxy", "geopolit", "war", "sanctions", "yields", "treasury",
    "recession", "jobs report", "nfp", "gdp", "central bank", "safe haven",
    "risk", "conflict", "military", "oil", "opec",
]


# ----------------------------------------------------------------------
# CORE LOGIC
# ----------------------------------------------------------------------

def fetch_headlines():
    """Pull headlines+summaries from all configured RSS feeds."""
    items = []
    for feed in FEEDS:
        try:
            parsed = feedparser.parse(feed["url"])
            for entry in parsed.entries[:40]:
                text = f"{entry.get('title', '')}. {entry.get('summary', '')}"
                items.append({
                    "source": feed["name"],
                    "title": entry.get("title", ""),
                    "text": text,
                    "link": entry.get("link", ""),
                })
        except Exception as e:
            print(f"[warn] could not fetch {feed['name']}: {e}")
    return items


def is_gold_relevant(text):
    t = text.lower()
    return any(kw in t for kw in GOLD_RELEVANCE_FILTER)


def score_text(text):
    """Return a signed float score for one headline/summary."""
    t = text.lower()
    score = 0.0
    hits = []
    for phrase, weight in KEYWORDS.items():
        if phrase in t:
            score += weight
            hits.append((phrase, weight))
    return score, hits


def score_all(items):
    relevant = [i for i in items if is_gold_relevant(i["text"])]
    scored = []
    for item in relevant:
        s, hits = score_text(item["text"])
        if hits:  # only keep items that actually matched a theme
            scored.append({**item, "score": s, "hits": hits})
    return scored


def summarize_today(scored_items):
    if not scored_items:
        return {"date": today_str(), "score": 0.0, "n_articles": 0, "top": []}
    total = sum(i["score"] for i in scored_items)
    avg = total / len(scored_items)
    top = sorted(scored_items, key=lambda i: abs(i["score"]), reverse=True)[:5]
    return {
        "date": today_str(),
        "score": round(avg, 2),
        "n_articles": len(scored_items),
        "top": [{"title": i["title"], "source": i["source"], "score": i["score"]} for i in top],
    }


def today_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ----------------------------------------------------------------------
# HISTORY / ROLLING BIAS
# ----------------------------------------------------------------------

def load_history():
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text())
    return []


def save_history(history):
    HISTORY_FILE.write_text(json.dumps(history, indent=2))


def append_today(history, today_summary):
    history = [h for h in history if h["date"] != today_summary["date"]]
    history.append(today_summary)
    history.sort(key=lambda h: h["date"])
    return history


def bias_for_window(history, days):
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    window = [h for h in history if h["date"] >= cutoff]
    if not window:
        return None
    scores = [h["score"] for h in window]
    avg = statistics.mean(scores)
    trend = scores[-1] - scores[0] if len(scores) > 1 else 0.0
    return {"avg_score": round(avg, 2), "n_days": len(window), "trend": round(trend, 2)}


def label(score):
    if score is None:
        return "not enough data yet"
    if score >= 2.5:
        return "STRONGLY BULLISH gold"
    if score >= 1:
        return "MODERATELY BULLISH gold"
    if score > -1:
        return "NEUTRAL / mixed"
    if score > -2.5:
        return "MODERATELY BEARISH gold"
    return "STRONGLY BEARISH gold"


# ----------------------------------------------------------------------
# REPORT
# ----------------------------------------------------------------------

def print_report(today_summary, history):
    print("=" * 60)
    print(f"GOLD (XAU/USD) NEWS BIAS REPORT — {today_summary['date']}")
    print("=" * 60)
    print(f"\nArticles scanned & scored today: {today_summary['n_articles']}")
    print(f"Today's raw score: {today_summary['score']}")

    print("\nTop headlines driving today's score:")
    for t in today_summary["top"]:
        direction = "BULLISH" if t["score"] > 0 else "BEARISH" if t["score"] < 0 else "NEUTRAL"
        print(f"  [{direction:>7} {t['score']:+.1f}] ({t['source']}) {t['title']}")

    print("\n--- ROLLING BIAS ---")
    for label_txt, days in [("1-Day", 1), ("1-Week", 7), ("1-Month", 30)]:
        w = bias_for_window(history, days)
        if w:
            print(f"{label_txt:8}: {label(w['avg_score']):24} "
                  f"(avg {w['avg_score']:+.2f} over {w['n_days']} day(s), trend {w['trend']:+.2f})")
        else:
            print(f"{label_txt:8}: not enough data yet")

    print("\n--- HOW TO READ THIS ---")
    print("Positive score  = bullish themes dominating (safe-haven demand,")
    print("                  dovish Fed, weak dollar, geopolitical escalation)")
    print("Negative score  = bearish themes dominating (hawkish Fed, strong")
    print("                  dollar, risk-on rally, de-escalation)")
    print("This is a NEWS-FLOW bias only — always confirm against price action")
    print("and the chart checklist in the README before trading it.")
    print("=" * 60)


def build_report_text(today_summary, history):
    """Build a short, phone-notification-friendly version of the report."""
    lines = [f"Gold News Bias — {today_summary['date']}"]
    for label_txt, days in [("1D", 1), ("1W", 7), ("1M", 30)]:
        w = bias_for_window(history, days)
        if w:
            lines.append(f"{label_txt}: {label(w['avg_score'])} ({w['avg_score']:+.2f})")
        else:
            lines.append(f"{label_txt}: not enough data yet")
    if today_summary["top"]:
        lines.append("")
        lines.append("Top headline:")
        t = today_summary["top"][0]
        lines.append(f"({t['source']}) {t['title']}")
    return "\n".join(lines)


def push_to_phone(today_summary, history):
    """
    Send the report to your phone via ntfy.sh (free, no signup).
    Set the NTFY_TOPIC environment variable (or GitHub Actions secret)
    to a unique, hard-to-guess topic name you also subscribe to in the
    ntfy app. Anyone who knows your topic name can read your pushes, so
    pick something random, e.g. "raouf-gold-bias-x7q2".
    """
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("[info] NTFY_TOPIC not set — skipping phone push.")
        return
    text = build_report_text(today_summary, history)
    try:
        requests.post(
            f"https://ntfy.sh/{topic}",
            data=text.encode("utf-8"),
            headers={"Title": "Gold Bias Report", "Priority": "default", "Tags": "moneybag"},
            timeout=10,
        )
        print("[info] Report pushed to phone.")
    except Exception as e:
        print(f"[warn] could not push notification: {e}")


# ----------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------

def main():
    print("Fetching news...")
    items = fetch_headlines()
    print(f"Fetched {len(items)} raw headlines from {len(FEEDS)} feeds.")

    scored = score_all(items)
    today_summary = summarize_today(scored)

    history = load_history()
    history = append_today(history, today_summary)
    save_history(history)

    print_report(today_summary, history)
    push_to_phone(today_summary, history)


if __name__ == "__main__":
    main()
