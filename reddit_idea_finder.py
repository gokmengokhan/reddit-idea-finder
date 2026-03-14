"""
Reddit Idea Finder — Discover unmet needs from Reddit discussions.

Searches public subreddits for posts and comments where users express
frustration, wishes for tools that don't exist, or manual pain points.
Read-only: no posting, commenting, or voting.
"""

import csv
import json
import os
import re
import sys
from datetime import datetime, timezone

import praw

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Phrases that signal an unmet need
SIGNAL_PHRASES = [
    "I wish there was",
    "I wish there were",
    "I wish someone would",
    "why isn't there",
    "why is there no",
    "there has to be a better way",
    "there must be a better way",
    "is there a tool",
    "is there an app",
    "does anyone know of a tool",
    "somebody make this",
    "someone should build",
    "someone needs to build",
    "I would pay for",
    "shut up and take my money",
    "I can't believe there's no",
    "there's no good way to",
    "I've been doing this manually",
    "I spend hours every week",
    "so frustrating that",
    "why is this so hard",
    "biggest pain point",
    "nothing on the market",
    "no good solution",
    "existing tools suck",
    "all the options are terrible",
]

# Subreddits to search (public, relevant to product ideas)
DEFAULT_SUBREDDITS = [
    "SomebodyMakeThis",
    "AppIdeas",
    "smallbusiness",
    "Entrepreneur",
    "startups",
    "SideProject",
    "indiehackers",
    "ProductManagement",
    "software",
    "Productivity",
    "freelance",
    "webdev",
    "digitalnomad",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_config():
    """Load Reddit API credentials from environment or .env file."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip())

    required = ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USERNAME", "REDDIT_PASSWORD"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        print(f"Error: missing environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env and fill in your Reddit API credentials.")
        sys.exit(1)

    return {
        "client_id": os.environ["REDDIT_CLIENT_ID"],
        "client_secret": os.environ["REDDIT_CLIENT_SECRET"],
        "username": os.environ["REDDIT_USERNAME"],
        "password": os.environ["REDDIT_PASSWORD"],
    }


def matches_signal(text):
    """Return matching signal phrases found in text."""
    text_lower = text.lower()
    return [phrase for phrase in SIGNAL_PHRASES if phrase.lower() in text_lower]


def extract_results(reddit, subreddits=None, limit=50, time_filter="month"):
    """
    Search subreddits for posts matching signal phrases.

    Args:
        reddit: authenticated praw.Reddit instance
        subreddits: list of subreddit names to search
        limit: max posts to fetch per subreddit
        time_filter: one of 'hour', 'day', 'week', 'month', 'year', 'all'

    Yields:
        dict with post/comment details and matched signals
    """
    subreddits = subreddits or DEFAULT_SUBREDDITS

    for sub_name in subreddits:
        print(f"  Scanning r/{sub_name}...", flush=True)
        try:
            subreddit = reddit.subreddit(sub_name)
            # Search with key phrases
            for phrase in SIGNAL_PHRASES[:10]:  # top 10 phrases to avoid rate limits
                try:
                    for post in subreddit.search(phrase, limit=limit, time_filter=time_filter):
                        signals = matches_signal(post.title + " " + (post.selftext or ""))
                        if signals:
                            yield {
                                "type": "post",
                                "subreddit": sub_name,
                                "title": post.title,
                                "text": (post.selftext or "")[:500],
                                "author": str(post.author) if post.author else "[deleted]",
                                "score": post.score,
                                "num_comments": post.num_comments,
                                "url": f"https://reddit.com{post.permalink}",
                                "created": datetime.fromtimestamp(
                                    post.created_utc, tz=timezone.utc
                                ).strftime("%Y-%m-%d"),
                                "signals": signals,
                            }
                except Exception as e:
                    print(f"    Search error in r/{sub_name} for '{phrase}': {e}")
                    continue
        except Exception as e:
            print(f"  Skipping r/{sub_name}: {e}")
            continue


def deduplicate(results):
    """Remove duplicate posts by URL."""
    seen = set()
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            yield r


def save_csv(results, path):
    """Save results to CSV."""
    fieldnames = [
        "type", "subreddit", "title", "text", "author",
        "score", "num_comments", "url", "created", "signals",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            row = dict(r)
            row["signals"] = "; ".join(row["signals"])
            writer.writerow(row)


def save_json(results, path):
    """Save results to JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Find unmet needs on Reddit")
    parser.add_argument(
        "--subreddits", nargs="+", default=None,
        help="Subreddits to search (default: built-in list)",
    )
    parser.add_argument(
        "--limit", type=int, default=25,
        help="Max posts per search query per subreddit (default: 25)",
    )
    parser.add_argument(
        "--time", default="month",
        choices=["hour", "day", "week", "month", "year", "all"],
        help="Time filter for search (default: month)",
    )
    parser.add_argument(
        "--output", default="results",
        help="Output filename without extension (default: results)",
    )
    parser.add_argument(
        "--format", default="both", choices=["csv", "json", "both"],
        help="Output format (default: both)",
    )
    args = parser.parse_args()

    config = load_config()

    print("Connecting to Reddit API...")
    reddit = praw.Reddit(
        client_id=config["client_id"],
        client_secret=config["client_secret"],
        user_agent="reddit-idea-finder/1.0 (personal research tool)",
        username=config["username"],
        password=config["password"],
    )
    print(f"Authenticated as: {reddit.user.me()}\n")

    print("Searching for unmet needs...")
    raw_results = list(extract_results(
        reddit,
        subreddits=args.subreddits,
        limit=args.limit,
        time_filter=args.time,
    ))

    results = list(deduplicate(raw_results))
    results.sort(key=lambda r: r["score"], reverse=True)

    print(f"\nFound {len(results)} unique results (from {len(raw_results)} total matches)")

    if results:
        if args.format in ("csv", "both"):
            csv_path = f"{args.output}.csv"
            save_csv(results, csv_path)
            print(f"Saved to {csv_path}")

        if args.format in ("json", "both"):
            json_path = f"{args.output}.json"
            save_json(results, json_path)
            print(f"Saved to {json_path}")

        # Print top 10 by score
        print("\n--- Top 10 by score ---\n")
        for i, r in enumerate(results[:10], 1):
            print(f"{i}. [{r['score']}↑] r/{r['subreddit']} — {r['title']}")
            print(f"   Signals: {', '.join(r['signals'][:3])}")
            print(f"   {r['url']}\n")
    else:
        print("No matching posts found.")


if __name__ == "__main__":
    main()
